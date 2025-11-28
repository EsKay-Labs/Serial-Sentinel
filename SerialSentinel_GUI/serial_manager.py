#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Manages serial port communication for the SerialSentinel application.

This module handles discovering serial ports, connecting, disconnecting,
reading data, writing data, and processing incoming data streams.
It is designed to be used by the main application to abstract serial
communication details.
"""
from __future__ import annotations

from typing import Callable, Optional
import serial
import serial.tools.list_ports
import threading
import time

# from collections import deque # Not currently used

# Assuming config.py is in the same package (serial_sentinel)
from .config import DEBUG_PLOTTING


class SerialManager:
    """Handles all aspects of serial port communication.
    
    This class provides a thread-safe interface for serial port operations including
    port discovery, connection management, asynchronous data reading, and data transmission.
    It uses callbacks to decouple serial communication from the main application logic.
    
    Attributes:
        serial_port: The active serial.Serial instance, None if disconnected
        is_connected: Connection status flag
        reading_thread: Background thread for reading serial data
        available_ports: List of discovered serial port device names
        
    Example:
        >>> manager = SerialManager(
        ...     logger_callback=print,
        ...     data_processor_callback=lambda data: print(f"RX: {data}")
        ... )
        >>> ports = manager.refresh_ports()
        >>> if manager.connect("COM3", "115200"):
        ...     manager.send_data("Hello")
        ...     manager.disconnect()
    """


    def __init__(
        self,
        logger_callback: Optional[Callable[[str], None]] = None,
        data_processor_callback: Optional[Callable[[str], None]] = None
    ) -> None:
        """Initialize the SerialManager.

        Args:
            logger_callback: Callback function for logging messages.
                Takes a single string argument. If None, uses default logger.
            data_processor_callback: Callback function for processing
                fully received lines of data. Takes a single string argument.
                If None, uses default processor.
        """
        self.serial_port: Optional[serial.Serial] = None
        self.is_connected: bool = False
        self.reading_thread: Optional[threading.Thread] = None
        self.stop_thread_flag: threading.Event = threading.Event()

        self.available_ports: list[str] = []

        # Callbacks with proper type hints
        self._log: Callable[[str], None] = (
            logger_callback if logger_callback else self._default_logger
        )
        self._process_data_line: Callable[[str], None] = (
            data_processor_callback
            if data_processor_callback
            else self._default_data_processor
        )

        # Internal buffer for assembling lines from raw serial data
        self._read_buffer: bytearray = bytearray()

        # Debug flag from config
        self._debug_plotting: bool = DEBUG_PLOTTING

    def _default_logger(self, message: str) -> None:
        """Default logger if none is provided."""
        print(f"SerialManager: {message}")

    def _default_data_processor(self, data_line: str) -> None:
        """Default data processor if none is provided."""
        self._log(f"Data received by SerialManager: {data_line}")

    def refresh_ports(self) -> list[str]:
        """Scan for available serial ports and update the internal list.

        Queries the system for available serial ports using pySerial's list_ports.
        Updates the `available_ports` attribute with discovered device names.

        Returns:
            List of discovered serial port device names (e.g., ["COM3", "/dev/ttyUSB0"]).
            Returns ["No ports found"] if no ports are detected.
            Returns ["Error scanning"] if an error occurs during scanning.

        Example:
            >>> manager = SerialManager()
            >>> ports = manager.refresh_ports()
            >>> if ports and ports[0] not in ["No ports found", "Error scanning"]:
            ...     print(f"Found {len(ports)} port(s)")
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
        """Establish a connection to the specified serial port.

        Opens the serial port with the given baud rate and starts a background
        thread for asynchronous data reading. If already connected, returns False.

        Args:
            port: Device name of the port to connect to (e.g., "COM3", "/dev/ttyUSB0")
            baud_rate_str: Baud rate as a string (e.g., "115200", "9600")

        Returns:
            True if connection was successful and reading thread started, False otherwise

        Raises:
            serial.SerialException: If port cannot be opened (port busy, doesn't exist, etc.)
            ValueError: If baud_rate_str cannot be converted to an integer

        Example:
            >>> manager = SerialManager()
            >>> if manager.connect("COM3", "115200"):
            ...     print("Connected successfully")
            ... else:
            ...     print("Connection failed")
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
        """Close the serial connection and stop the reading thread.

        Signals the reading thread to stop, waits for it to finish (timeout 1s),
        then closes the serial port. Safe to call even if not connected.

        Example:
            >>> manager.connect("COM3", "115200")
            >>> # ... use the connection ...
            >>> manager.disconnect()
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

    def _ensure_thread_stopped(self) -> None:
        """Ensure the reading thread is stopped and joined.

        Internal helper method that signals the thread to stop and waits for
        it to finish with a 1-second timeout.
        """
        if self.reading_thread and self.reading_thread.is_alive():
            self.stop_thread_flag.set()
            self.reading_thread.join(timeout=1.0)
        self.reading_thread = None

    def _start_read_thread(self) -> bool:
        """Start the serial data reading thread.

        Creates and starts a daemon thread that continuously reads from the serial
        port. Ensures any previous thread is stopped before starting a new one.

        Returns:
            True if thread started successfully, False otherwise
        """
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
        """Continuously read data from the serial port in a separate thread.

        This method runs in a daemon thread and performs the following:
        1. Reads raw bytes from the serial port (up to 1024 bytes at a time)
        2. Buffers bytes until complete lines (terminated by '\\n') are assembled
        3. Decodes lines from UTF-8 and calls the data_processor_callback
        4. Handles encoding errors gracefully with 'replace' error handling
        5. Exits when stop_thread_flag is set or port closes

        Thread Safety:
            This method is designed to run in a separate thread. The data_processor_callback
            must be thread-safe or use appropriate synchronization (e.g., Tkinter's after()).

        Error Handling:
            - SerialException: Exits loop, logs error, sets disconnected state
            - UnicodeDecodeError: Logs error, continues processing
            - General exceptions: Logs error, exits loop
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
        """Pause reading serial data by stopping the read thread.

        The serial port remains open, but data reading is suspended.
        Call resume_reading() to restart.
        """
        if self.is_connected and self.reading_thread and self.reading_thread.is_alive():
            self._log("Pausing serial reading.")
            self.stop_thread_flag.set()
            # The read loop will terminate. We don't close the port here.
            # self.reading_thread.join(timeout=0.5) # Optional: wait for it to finish
            # self.reading_thread = None # Thread will exit, _ensure_thread_stopped handles this
        else:
            self._log("Cannot pause: Not connected or reading thread not active.")

    def resume_reading(self) -> bool:
        """Resume reading serial data if connected by restarting the read thread.

        Returns:
            True if reading resumed or already active, False if not connected
        """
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
        """Send data to the connected serial port.

        Automatically appends a newline character ('\\n') to the data before sending.
        Data is encoded as UTF-8 before transmission.

        Args:
            data_to_send: String data to send. Empty string is valid (no-op).

        Returns:
            True if data was sent successfully or data_to_send was empty, False otherwise

        Raises:
            serial.SerialException: If port write operation fails (e.g., disconnection occurred)

        Example:
            >>> manager.connect("COM3", "115200")
            >>> manager.send_data("AT+VERSION?")
            True
            >>> manager.send_data("")  # Empty string is valid
            True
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
    def test_logger(message: str) -> None:
        print(f"[TestApp] {message}")

    def test_data_handler(data: str) -> None:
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
