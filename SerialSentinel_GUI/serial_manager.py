#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Manages serial port communication for the SerialSentinel application.

This module handles discovering serial ports, connecting, disconnecting,
reading data, writing data, and processing incoming data streams.
It is designed to be used by the main application to abstract serial
communication details.
"""

import serial
import serial.tools.list_ports
import threading
import time

# from collections import deque # Not currently used

# Assuming config.py is in the same package (serial_sentinel)
from .config import DEBUG_PLOTTING


class SerialManager:
    """
    Handles all aspects of serial port communication.
    """

    def __init__(self, logger_callback=None, data_processor_callback=None):
        """
        Initializes the SerialManager.

        Args:
            logger_callback (callable, optional): Callback function for logging messages.
                                                  Should accept a single string argument.
            data_processor_callback (callable, optional): Callback function for processing
                                                          fully received lines of data.
                                                          Should accept a single string argument.
        """
        self.serial_port = None
        self.is_connected = False
        self.reading_thread = None
        self.stop_thread_flag = threading.Event()  # For cleaner thread stopping

        self.available_ports = []

        # Callbacks
        self._log = logger_callback if logger_callback else self._default_logger
        self._process_data_line = (
            data_processor_callback
            if data_processor_callback
            else self._default_data_processor
        )

        # Internal buffer for assembling lines from raw serial data
        self._read_buffer = bytearray()

        # Debug flag from config
        self._debug_plotting = DEBUG_PLOTTING

    def _default_logger(self, message: str) -> None:
        """Default logger if none is provided."""
        print(f"SerialManager: {message}")

    def _default_data_processor(self, data_line: str) -> None:
        """Default data processor if none is provided."""
        self._log(f"Data received by SerialManager: {data_line}")

    def refresh_ports(self) -> list:
        """
        Scans for available serial ports and updates the internal list.

        Returns:
            list: A list of strings, where each string is a device name (e.g., "COM3", "/dev/ttyUSB0").
                  Returns ["No ports found"] or ["Error scanning"] on issues.
        """
        self._log("Scanning for ports...\n")
        try:
            ports = serial.tools.list_ports.comports()
            if ports:
                self.available_ports = [port.device for port in ports]

                for port in ports:
                    log_message = f"Device: {port.device}\n"
                    log_message += f"Desc: {port.description}\n"
                    log_message += f"HWID: {port.hwid}"
                    self._log(log_message)
            else:
                self.available_ports = ["No ports found"]
                self._log("  No ports found.")  # Also log this case for clarity
        except Exception as e:
            self._log(f"Error scanning ports: {e}")
            self.available_ports = ["Error scanning"]
        return self.available_ports

    def connect(self, port: str, baud_rate_str: str) -> bool:
        """
        Establishes a connection to the specified serial port.

        Args:
            port (str): The device name of the port to connect to (e.g., "COM3").
            baud_rate_str (str): The baud rate as a string (e.g., "115200").

        Returns:
            bool: True if connection was successful, False otherwise.
        """
        if self.is_connected:
            self._log("Already connected. Please disconnect first.")
            return False

        if port == "No ports found" or port == "Error scanning":
            self._log("Error: No valid serial port selected.")
            return False

        try:
            baud_rate = int(baud_rate_str)
        except ValueError:
            self._log(f"Error: Invalid Baud Rate selected '{baud_rate_str}'.")
            return False

        try:
            self._log(f"Attempting to connect to {port} at {baud_rate} baud...\n")
            self.serial_port = serial.Serial(port, baud_rate, timeout=0.1)
            self.is_connected = True
            self._log(f"Connected to {port} at {baud_rate} baud.\n")

            self.stop_thread_flag.clear()
            if self._start_read_thread():
                return True
            else:  # Failed to start thread, treat as connection failure
                self.is_connected = False
                self.serial_port.close()  # Ensure port is closed
                self.serial_port = None
                self._log("Failed to start reading thread.")
                return False
        except serial.SerialException as e:
            self._log(f"Error connecting to {port}: {e}")
            self.serial_port = None
            self.is_connected = False
            return False
        except Exception as e:
            self._log(f"Unexpected error during connection: {e}")
            self.serial_port = None
            self.is_connected = False
            return False

    def disconnect(self) -> None:
        """
        Closes the serial connection and stops the reading thread.
        """
        if not self.is_connected:
            self._log("Not connected.")
            return

        if self.serial_port and self.serial_port.is_open:
            try:
                self.stop_thread_flag.set()  # Signal the thread to stop
                if self.reading_thread and self.reading_thread.is_alive():
                    self.reading_thread.join(timeout=1.0)  # Wait for thread to finish

                self.serial_port.close()
                self._log("Disconnected.")
            except serial.SerialException as e:
                self._log(f"Error disconnecting: {e}")
            except Exception as e:
                self._log(f"Unexpected error during disconnection: {e}")

        self.serial_port = None
        self.is_connected = False
        # self.reading_thread = None # Cleared by _ensure_thread_stopped
        self.stop_thread_flag.clear()  # Reset for next connection
        self._ensure_thread_stopped()

    def _ensure_thread_stopped(self):
        """Helper to ensure the reading thread is stopped and joined."""
        if self.reading_thread and self.reading_thread.is_alive():
            self.stop_thread_flag.set()
            self.reading_thread.join(timeout=1.0)
        self.reading_thread = None

    def _start_read_thread(self) -> bool:
        """Starts the serial data reading thread."""
        if (
            not self.is_connected
            or not self.serial_port
            or not self.serial_port.is_open
        ):
            self._log("Cannot start read thread: not connected or port not open.")
            return False

        self._ensure_thread_stopped()  # Ensure any previous thread is stopped
        self.stop_thread_flag.clear()
        self.reading_thread = threading.Thread(
            target=self._read_serial_data_loop, daemon=True
        )
        try:
            self.reading_thread.start()
            return True
        except RuntimeError as e:
            self._log(f"Error starting read thread: {e}")
            return False

    def _read_serial_data_loop(self) -> None:
        """
        Continuously reads data from the serial port in a separate thread.
        Processes data line by line and calls the data_processor_callback.
        """
        if self._debug_plotting:  # Replace with actual debug flag from config
            self._log("Reading thread started.")

        while not self.stop_thread_flag.is_set():
            if not self.serial_port or not self.serial_port.is_open:
                if self._debug_plotting:
                    self._log("Port closed or invalid, stopping read thread.")
                break

            try:
                if self.serial_port.in_waiting > 0:
                    new_data = self.serial_port.read(
                        min(1024, self.serial_port.in_waiting)
                    )
                    if new_data:
                        self._read_buffer.extend(new_data)

                        # Process complete lines
                        while b"\n" in self._read_buffer:
                            line_bytes, self._read_buffer = self._read_buffer.split(
                                b"\n", 1
                            )
                            if (
                                line_bytes
                            ):  # Ensure it's not an empty line from consecutive newlines
                                try:
                                    data_str = line_bytes.decode(
                                        "utf-8", errors="replace"
                                    ).replace("\r", "")
                                    if data_str and self._process_data_line:
                                        # Schedule callback on the main thread if this manager is used with Tkinter
                                        # For now, direct call for simplicity, assuming callback is thread-safe or handled by caller
                                        self._process_data_line(data_str.strip())
                                except UnicodeDecodeError as ude:
                                    self._log(
                                        f"Error decoding line: {ude}. Raw: {line_bytes}"
                                    )
                                except Exception as e:
                                    self._log(f"Error processing decoded line: {e}")
            except serial.SerialException as e:
                self._log(f"SerialException in read thread: {e}")
                # Consider a mechanism to signal the main app about this error
                break  # Exit loop on serial error
            except Exception as e:
                self._log(f"Exception in read thread: {e}")
                break  # Exit loop on other critical errors

            time.sleep(0.005)  # Small sleep to prevent busy-waiting

        if (
            self._read_buffer and not self.stop_thread_flag.is_set()
        ):  # Process any remaining partial line if not stopping due to error
            try:
                data_str = self._read_buffer.decode("utf-8", errors="replace").replace(
                    "\r", ""
                )
                if data_str and self._process_data_line:
                    self._process_data_line(data_str.strip())
            except Exception as e:
                self._log(f"Error processing remaining buffer: {e}")
        self._read_buffer.clear()

        if self._debug_plotting:
            self._log("Reading thread finished.")

        # If the loop exited due to an error or port closure, ensure disconnected state
        if (
            self.is_connected and not self.stop_thread_flag.is_set()
        ):  # if not explicitly disconnected
            self._log("Read loop terminated unexpectedly. Setting disconnected state.")
            # This part needs careful handling to interact with the main app thread if UI updates are needed
            # For now, just internal state:
            self.is_connected = False
            # A callback to inform the main app would be good here, e.g., self._notify_status_change(connected=False, error="Read loop terminated")

    def pause_reading(self) -> None:
        """Pauses the reading of serial data by stopping the read thread."""
        if self.is_connected and self.reading_thread and self.reading_thread.is_alive():
            self._log("Pausing serial reading.")
            self.stop_thread_flag.set()
            # The read loop will terminate. We don't close the port here.
            # self.reading_thread.join(timeout=0.5) # Optional: wait for it to finish
            # self.reading_thread = None # Thread will exit, _ensure_thread_stopped handles this
        else:
            self._log("Cannot pause: Not connected or reading thread not active.")

    def resume_reading(self) -> bool:
        """Resumes reading serial data if connected by restarting the read thread."""
        if self.is_connected and (
            not self.reading_thread or not self.reading_thread.is_alive()
        ):
            self._log("Resuming serial reading.")
            return self._start_read_thread()
        elif self.is_connected:
            self._log("Reading thread already active or no need to resume.")
            return True  # Already running or no action needed
        else:
            self._log("Cannot resume: Not connected.")
            return False

    def send_data(self, data_to_send: str) -> bool:
        """
        Sends data to the connected serial port. Appends a newline.

        Args:
            data_to_send (str): The string data to send.

        Returns:
            bool: True if data was sent successfully, False otherwise.
        """
        if self.is_connected and self.serial_port and self.serial_port.is_open:
            if data_to_send:
                try:
                    full_data = data_to_send + "\n"
                    self.serial_port.write(full_data.encode("utf-8"))
                    return True
                except serial.SerialException as e:
                    self._log(f"Error sending data: {e}")
                    return False
                except Exception as e:
                    self._log(f"Unexpected error sending data: {e}")
                    return False
            return True  # Sending empty string is not an error
        else:
            self._log("Cannot send: Not connected.")
            return False


if __name__ == "__main__":
    # Example Usage (for testing SerialManager independently)

    # Define a simple logger and data processor for testing
    def test_logger(message):
        print(f"[TestApp] {message}")

    def test_data_handler(data):
        print(f"[TestApp] Data Received: '{data}'")

    manager = SerialManager(
        logger_callback=test_logger, data_processor_callback=test_data_handler
    )

    ports = manager.refresh_ports()
    test_logger(f"Available ports: {ports}")

    if ports and ports[0] not in ["No ports found", "Error scanning"]:
        selected_port = ports[0]  # Or choose one
        # selected_baud = "9600" # Or from config.DEFAULT_BAUD_RATE
        from serial_sentinel.config import DEFAULT_BAUD_RATE  # Test import

        selected_baud = DEFAULT_BAUD_RATE

        test_logger(
            f"Attempting to connect to {selected_port} at {selected_baud} baud."
        )
        if manager.connect(selected_port, selected_baud):
            test_logger("Connection successful. Waiting for data for 10 seconds...")

            # Test sending data
            manager.send_data("Hello from SerialManager test!")

            time.sleep(10)
            test_logger("Disconnecting...")
            manager.disconnect()
            test_logger("Test finished.")
        else:
            test_logger("Connection failed.")
    else:
        test_logger("No suitable ports found for testing.")
