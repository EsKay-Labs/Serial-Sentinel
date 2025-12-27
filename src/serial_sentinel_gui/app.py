#!/usr/bin/env python3
import tkinter
import tkinter.font as tkFont
import customtkinter as ctk
import serial  # Keep for SerialException

import threading  # For type checking
import time  # For type checking

from collections import deque, OrderedDict  # For runtime
from tkinter import filedialog, messagebox  # For type checking
from typing import (
    Deque,
    OrderedDict as OrderedDictType,
    Optional,
    Any,
    List,
    Dict,
    Callable,
    Tuple,
)


from pathlib import Path
import sys  # Added for log_message stderr printing

# --- Plotting Imports ---
import matplotlib

matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import numpy as np

# --- Appearance Settings ---
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

# --- Configuration Import ---
from .core.config import COMMON_BAUD_RATES, DEFAULT_FONT_SIZE, MAX_DATA_POINTS, COLOR_PALETTES, DEBUG_PLOTTING, DEFAULT_BAUD_RATE, DEFAULT_PALETTE, TEXT_UPDATE_BATCH_SIZE, PLOT_UPDATE_INTERVAL_MS
from .core.ipc_handler import IPCHandler
from .core.serial_manager import SerialManager
from .core.plot_manager import PlotManager
from .gui.connection_frame import ConnectionFrame
from .gui.display_frame import DisplayFrame
from .gui.appearance_frame import AppearanceFrame
from .gui.ui_manager import UIManager
from .core.utils import get_available_fonts, apply_appearance_mode_to_color
from .core.log_manager import LogManager
from .core.data_parser import DataParser

# Determine Project Root dynamically for app.py
# __file__ is app.py
# .parent is SerialSentinel_GUI/
# .parent.parent is the project root
PROJECT_ROOT_APP = Path(__file__).resolve().parents[2]

# Updated log file path for general app logging (relative to project root)
# delegated to LogManager
LOG_FILE_PATH = (
    PROJECT_ROOT_APP / "logs" / "app_general_logs" / "serial_sentinel_app.log"
)

# Old MCP IPC Configuration constants are now removed from here, they are in ipc_handler.py


# --- Main Application Class ---
class SerialSentinelApp(ctk.CTk):
    """
    Main application class for Serial Sentinel.

    Manages the GUI, serial communication (via SerialManager),
    plotting (via PlotManager), and overall application logic.
    """

    def __init__(self) -> None:
        """
        Initialize the SerialSentinelApp.

        Sets up the main window, serial manager, plot manager, UI variables,
        and lays out all GUI components.
        """
        super().__init__()

        # --- Window Configuration ---
        self.title("Serial Sentinel")
        self.geometry("950x750")
        self.minsize(750, 550)

        # --- Grid Configuration for Expansion ---
        self.columnconfigure(0, weight=0)  # Left sidebar, fixed width
        self.columnconfigure(1, weight=1)  # Right content area, expands
        self.rowconfigure(0, weight=1)  # Main row, expands vertically

        # --- Core Managers ---
        self.log_manager: LogManager = LogManager(LOG_FILE_PATH)
        self.data_parser: DataParser = DataParser()

        # --- Serial Manager ---
        self.serial_manager: SerialManager = SerialManager(
            logger_callback=self.log_message,  # For UI logging
            data_processor_callback=self.process_incoming_data,  # For handling data lines
        )
        self.is_connected: bool = (
            False  # App's view of connection state, should mirror SerialManager
        )

        # --- Performance Optimizations ---
        self.text_buffer: List[str] = []
        self.text_update_after: Optional[str] = None  # Stores the after_id
        self.last_text_update_time: float = time.time()

        # --- Copy Mode State ---
        self.copy_mode: bool = False
        self.copy_mode_was_connected: bool = False

        # --- Plotting State ---
        self.plot_enabled: ctk.BooleanVar = ctk.BooleanVar(value=False)
        self.plot_update_job: Optional[str] = None  # Stores the after_id
        self.new_plot_data_available: bool = False

        # Data storage for plotting
        self.plot_time: Deque[float] = deque(
            maxlen=MAX_DATA_POINTS
        )  # Assuming time is float or int
        self.data_counter: int = 0

        # Dynamic series data storage
        self.plot_data_series: OrderedDictType[str, Deque[float]] = OrderedDict()
        # Default plot colors
        self.plot_colors: List[str] = [
            "#E67E22",
            "#2ECC71",
            "#3498DB",
            "#9B59B6",
            "#F1C40F",
            "#E74C3C",
            "#1ABC9C",
            "#34495E",
        ]

        # --- UI State ---
        self.selected_baud_rate: ctk.StringVar = ctk.StringVar(value=DEFAULT_BAUD_RATE)
        self.view_mode: ctk.StringVar = ctk.StringVar(value="Both")
        # Font state
        self.available_fonts: List[str] = get_available_fonts()
        self.font_family: ctk.StringVar = ctk.StringVar(
            value=self.available_fonts[0] if self.available_fonts else "TkFixedFont"
        )
        self.font_size: ctk.IntVar = ctk.IntVar(value=DEFAULT_FONT_SIZE)
        self.font_bold: ctk.BooleanVar = ctk.BooleanVar(value=False)
        self.color_palette_name: ctk.StringVar = ctk.StringVar(value=DEFAULT_PALETTE)

        # --- UI Manager ---
        self.ui_manager: UIManager = UIManager(self)
        # --- Left Frame for Controls ---
        self.frame_left: ctk.CTkFrame = ctk.CTkFrame(self, width=240, corner_radius=0)
        self.frame_left.grid(row=0, column=0, rowspan=2, sticky="nsew")

        # --- Control Sections within Left Frame ---
        current_row: int = 0

        # -- Connection Section --
        self.conn_frame: ctk.CTkFrame = ctk.CTkFrame(
            self.frame_left, fg_color="transparent"
        )
        self.conn_frame.grid(
            row=current_row, column=0, padx=10, pady=(10, 5), sticky="ew"
        )
        self.conn_frame.grid_columnconfigure(0, weight=1)
        current_row += 1

        # Instantiate ConnectionFrame
        app_callbacks_conn: Dict[str, Callable[..., Any]] = {
            "refresh_ports": self.refresh_ports,
            "toggle_connection": self.toggle_connection,
            "port_selected": self.port_selected,
        }
        ui_vars_conn: Dict[str, ctk.Variable] = {  # type: ignore
            "selected_baud_rate_var": self.selected_baud_rate
        }
        static_configs_conn: Dict[str, Any] = {"common_baud_rates": COMMON_BAUD_RATES}

        self.connection_ui: ConnectionFrame = ConnectionFrame(
            master=self.conn_frame,
            app_callbacks=app_callbacks_conn,
            ui_vars=ui_vars_conn,
            static_configs=static_configs_conn,
        )
        self.connection_ui.grid(row=0, column=0, sticky="ew", padx=0, pady=0)

        # -- Display Section --
        self.display_frame: ctk.CTkFrame = (
            ctk.CTkFrame(  # This is the container for DisplayFrame
                self.frame_left, fg_color="transparent"
            )
        )
        self.display_frame.grid(row=current_row, column=0, padx=10, pady=5, sticky="ew")
        current_row += 1

        # Instantiate DisplayFrame
        app_callbacks_display: Dict[str, Callable[..., Any]] = {
            "change_view": self.change_view,
            "toggle_plotting": self.toggle_plotting,
            "clear_all": self.clear_all,
        }
        ui_vars_display: Dict[str, ctk.Variable] = {  # type: ignore
            "view_mode_var": self.view_mode,
            "plot_enabled_var": self.plot_enabled,
        }
        self.display_ui: DisplayFrame = DisplayFrame(
            master=self.display_frame,  # Pass the existing container frame
            app_callbacks=app_callbacks_display,
            ui_vars=ui_vars_display,
        )
        self.display_ui.pack(
            fill="both", expand=True, padx=0, pady=0
        )  # Ensure the DisplayFrame itself is packed into its master

        # -- Appearance Section --
        self.appearance_frame: ctk.CTkFrame = ctk.CTkFrame(
            self.frame_left, fg_color="transparent"
        )
        self.appearance_frame.grid(
            row=current_row, column=0, padx=10, pady=5, sticky="new"
        )
        self.appearance_frame.grid_columnconfigure(0, weight=1)
        current_row += 1

        # Instantiate AppearanceFrame
        app_callbacks_appearance: Dict[str, Callable[..., Any]] = {
            "change_font": self.change_font,
            "apply_palette": self.apply_palette,
        }
        ui_vars_appearance: Dict[str, ctk.Variable] = {  # type: ignore
            "font_family_var": self.font_family,
            "font_size_var": self.font_size,
            "font_bold_var": self.font_bold,
            "color_palette_var": self.color_palette_name,
        }
        static_configs_appearance: Dict[str, Any] = {
            "available_fonts": self.available_fonts,
            "color_palettes_keys": list(
                COLOR_PALETTES.keys()
            ),  # COLOR_PALETTES from .config import
        }
        self.appearance_ui: AppearanceFrame = AppearanceFrame(
            master=self.appearance_frame,  # Pass the existing container frame
            app_callbacks=app_callbacks_appearance,
            ui_vars=ui_vars_appearance,
            static_configs=static_configs_appearance,
        )
        self.appearance_ui.pack(fill="both", expand=True, padx=0, pady=0)

        # --- Right Side ---
        # Frame to hold text and plot
        self.frame_right: ctk.CTkFrame = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_right.grid(
            row=0, column=1, padx=(0, 20), pady=(10, 0), sticky="nsew"
        )
        self.frame_right.grid_rowconfigure(0, weight=0)  # Text buttons (fixed height)
        self.frame_right.grid_rowconfigure(1, weight=1)  # Text area (expandable)
        self.frame_right.grid_rowconfigure(2, weight=1)  # Plot area (expandable)
        self.frame_right.grid_columnconfigure(0, weight=1)

        # --- Text Control Buttons (Always at the very top) ---
        self.text_buttons_frame: ctk.CTkFrame = ctk.CTkFrame(self.frame_right)
        self.text_buttons_frame.grid(row=0, column=0, padx=0, pady=(0, 5), sticky="ew")

        self.button_copy_mode: ctk.CTkButton = ctk.CTkButton(
            self.text_buttons_frame,
            text="Copy Mode",
            width=100,
            command=self.toggle_copy_mode,
        )
        self.button_copy_mode.pack(side=ctk.LEFT, padx=5, pady=5)

        self.button_copy_all: ctk.CTkButton = ctk.CTkButton(
            self.text_buttons_frame,
            text="Copy All",
            width=100,
            command=self.copy_all_text,
        )
        self.button_copy_all.pack(side=ctk.LEFT, padx=5, pady=5)

        self.button_save_log: ctk.CTkButton = ctk.CTkButton(
            self.text_buttons_frame, text="Save Log", width=100, command=self.save_log
        )
        self.button_save_log.pack(side=ctk.LEFT, padx=5, pady=5)

        # --- Text Area ---
        self.textbox_receive: ctk.CTkTextbox = ctk.CTkTextbox(
            self.frame_right,
            wrap="word",
            state="disabled",
            font=self._get_current_font(),
        )
        self.textbox_receive.grid(row=1, column=0, padx=0, pady=(0, 5), sticky="nsew")

        # Apply initial palette and configure tags
        self.apply_palette(initial_setup=True)

        # --- Plotting Area ---
        self.frame_plot: ctk.CTkFrame = ctk.CTkFrame(self.frame_right, corner_radius=5)
        # Grid placement of frame_plot is handled by change_view method

        # PlotManager Setup
        app_theme_helpers: Dict[str, Callable[..., Any]] = {
            "_apply_appearance_mode": apply_appearance_mode_to_color,
            "logger_callback": self.log_message,  # PlotManager can log using app's logger
        }
        plot_data_references: Dict[str, Any] = {
            "plot_time": self.plot_time,
            "plot_data_series": self.plot_data_series,
        }
        plot_configurations: Dict[str, Any] = {
            "plot_colors": self.plot_colors,  # from app instance
            "debug_plotting": DEBUG_PLOTTING,  # from config import
        }
        self.plot_manager: PlotManager = PlotManager(
            master_frame=self.frame_plot,
            app_theme_methods=app_theme_helpers,
            plot_data_refs=plot_data_references,
            plot_config=plot_configurations,
        )
        # The Matplotlib setup (fig, ax, canvas, toolbar) is now inside PlotManager.
        # We need to pack the toolbar from PlotManager into self.frame_plot.
        plot_toolbar: NavigationToolbar2Tk = self.plot_manager.get_toolbar()
        plot_toolbar.pack(side=ctk.BOTTOM, fill=ctk.X)

        # Initial theme update for the plot via PlotManager
        self.plot_manager.update_theme_colors()

        # --- Send Input Area ---
        self.frame_send: ctk.CTkFrame = ctk.CTkFrame(self, corner_radius=5)
        self.frame_send.grid(row=1, column=1, padx=(0, 20), pady=(10, 10), sticky="sew")
        self.frame_send.grid_columnconfigure(0, weight=1)

        self.entry_send: ctk.CTkEntry = ctk.CTkEntry(
            self.frame_send, placeholder_text="Type command to send..."
        )
        self.entry_send.grid(row=0, column=0, padx=(10, 5), pady=10, sticky="ew")
        self.entry_send.bind("<Return>", self.send_data_event)  # type: ignore

        self.button_send: ctk.CTkButton = ctk.CTkButton(
            self.frame_send, text="Send", width=70, command=self.send_data
        )
        self.button_send.grid(row=0, column=1, padx=(5, 10), pady=10, sticky="e")

        # --- Initial Setup ---
        self.refresh_ports()
        self.update_ui_state()
        self.change_view()

        # --- IPC Handler Setup ---
        self.ipc_handler = IPCHandler(self)
        self.ipc_handler.start_mcp_trigger_polling()

    # Old MCP Dump Trigger Logic methods (check_for_mcp_dump_trigger,
    # start_mcp_trigger_polling, stop_mcp_trigger_polling) are now removed from here.
    # They are managed by the IPCHandler instance.

    # --- Helper Functions ---
    def _get_current_font(self) -> ctk.CTkFont:
        """
        Gets the current font configuration as a CTkFont object.
        Delegated to UIManager.
        """
        return self.ui_manager.get_current_font()

    def _get_color_from_palette(self, key: str) -> str:
        """
        Gets the appropriate color from the current palette based on light/dark mode.
        Delegated to UIManager.
        """
        return self.ui_manager.get_color_from_palette(key)

    # --- UI Update Functions ---
    def update_text_colors(self) -> None:
        """
        Update text tag colors in the receiving textbox based on the selected palette.
        Delegated to UIManager.
        """
        self.ui_manager.update_text_colors()

    def update_ui_state(self) -> None:
        """
        Enable/disable UI elements based on the current connection status.
        Delegated to UIManager.
        """
        self.ui_manager.update_ui_state()

    # --- Layout, Font, Color Changes ---
    def change_view(self, *args: Any) -> None:
        """
        Show/hide text and plot areas based on the radio button selection in `DisplayFrame`.
        Delegated to UIManager.
        """
        self.ui_manager.change_view(*args)

    def change_font(self, *args: Any) -> None:
        """
        Update the font of the text output area (`self.textbox_receive`).
        Delegated to UIManager.
        """
        self.ui_manager.change_font(*args)

    def apply_palette(self, *args: Any, initial_setup: bool = False) -> None:
        """
        Applies the selected color palette and re-highlights existing text.
        Delegated to UIManager.
        """
        self.ui_manager.apply_palette(*args, initial_setup=initial_setup)

    def reapply_highlighting(self) -> None:
        """
        Re-apply highlighting tags to all existing text in `self.textbox_receive`
        based on the current color palette.
        Delegated to UIManager.
        """
        self.ui_manager.reapply_highlighting()

    def _apply_highlight_to_range(
        self, text_chunk_content: str, start_index: str, end_index: str
    ) -> None:
        """
        Internal helper to apply highlighting logic to a given text range.
        Delegated to UIManager.
        """
        self.ui_manager.apply_highlight_to_range(
            text_chunk_content, start_index, end_index
        )

    # --- Serial Port Functions ---
    def refresh_ports(self) -> None:
        """
        Scan for available serial ports using `SerialManager` and update the
        port selection dropdown in `ConnectionFrame`.
        """
        port_list: List[str] = self.serial_manager.refresh_ports()
        if hasattr(self, "connection_ui"):
            self.connection_ui.update_port_options(port_list)
        # The logic to set the default selection is now within ConnectionFrame.update_port_options

    def port_selected(self, selected_port: str) -> None:
        """
        Callback method executed when a port is selected in the `ConnectionFrame`.

        Stores the selected port name in `self.current_selected_port`.

        Args:
            selected_port (str): The name of the selected serial port.
        """
        print(f"App: Port selected via ConnectionFrame: {selected_port}")
        self.current_selected_port = selected_port

    def toggle_connection(self) -> None:
        """
        Connect or disconnect from the selected serial port using `SerialManager`.

        Updates UI state, clears plot data on new connection, and starts/stops
        the plot update loop accordingly.
        Validates selected port and baud rate before attempting connection.
        """
        if self.is_connected:  # App's view of connection state
            self.serial_manager.disconnect()
            self.is_connected = False  # Update app's state
            # self.log_message("Disconnected.\n") # Logged by SerialManager via callback
            self.stop_plot_update_loop()  # Stop plotting if it was running
        else:
            port: Optional[str] = self.current_selected_port
            baud_rate_str: str = self.selected_baud_rate.get()

            # Validation for port and baud_rate_str
            if not port or port == "No ports found" or port == "Error scanning":
                self.log_message("Error: No valid serial port selected.\n")
                self.update_ui_state()
                return

            try:
                int(baud_rate_str)  # Validate if baud_rate_str is a valid integer
            except ValueError:
                self.log_message(
                    f"Error: Invalid Baud Rate selected '{baud_rate_str}'.\n"
                )
                self.update_ui_state()
                return

            if self.serial_manager.connect(
                port, baud_rate_str
            ):  # `port` is now guaranteed to be str
                self.is_connected = True
                # self.log_message(f"Connected to {port} at {baud_rate_str} baud.\n") # Logged by SM
                self.clear_plot_data()
                if self.plot_enabled.get():
                    self.start_plot_update_loop()
            else:
                self.is_connected = False
                # self.log_message(f"Error connecting to {port}.\n") # Logged by SM

        self.update_ui_state()

    def toggle_copy_mode(self) -> None:
        """
        Toggle copy mode.

        When entering copy mode:
        - Pauses serial reading if connected.
        - Enables text selection in the textbox.
        - Updates the copy mode button text.

        When exiting copy mode:
        - Resumes serial reading if it was paused.
        - Disables text selection.
        - Updates UI state.
        """
        self.copy_mode = not self.copy_mode

        if self.copy_mode:
            # Entering copy mode
            self.button_copy_mode.configure(text="Resume Serial")
            self.copy_mode_was_connected = self.is_connected
            if self.is_connected:
                self.serial_manager.pause_reading()
                self.log_message("--- Copy Mode Active: Serial Reading Paused ---\n")
                self.textbox_receive.configure(state="normal")  # Allow selection
            else:
                # Not connected, but entering copy mode for existing text
                self.textbox_receive.configure(state="normal")
                self.log_message("--- Copy Mode Active (Not Connected) ---\n")
        else:
            # Exiting copy mode
            self.button_copy_mode.configure(text="Copy Mode")
            self.textbox_receive.configure(state="disabled")  # Disable editing
            if self.copy_mode_was_connected:
                if self.serial_manager.resume_reading():
                    self.is_connected = self.serial_manager.is_connected  # Sync state
                    if self.is_connected:
                        self.log_message(
                            "--- Copy Mode Deactivated: Serial Reading Resumed ---\n"
                        )
                    else:
                        self.log_message(
                            "--- Copy Mode Deactivated: Serial port not connected. Please reconnect. ---\n"
                        )
                else:
                    self.log_message(
                        "--- Copy Mode Deactivated: Failed to resume. Please reconnect. ---\n"
                    )
                    self.is_connected = False
                self.update_ui_state()
            else:
                self.log_message("--- Copy Mode Deactivated (Was Not Connected) ---\n")

    def copy_all_text(self) -> None:
        """Copy all text from the `self.textbox_receive` to the clipboard."""
        text: str = self.textbox_receive.get("1.0", "end-1c")
        self.clipboard_clear()
        self.clipboard_append(text)
        self.log_message("--- All text copied to clipboard ---\n")

    def save_log(self) -> None:
        """Save the contents of `self.textbox_receive` to a user-selected file."""
        file_path: Optional[str] = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
            title="Save Serial Log",
        )

        if file_path:
            try:
                text: str = self.textbox_receive.get("1.0", "end-1c")
                self.log_manager.save_session_log(text, file_path)
                self.log_message(f"--- Log saved to {file_path} ---\n")
            except Exception as e:
                messagebox.showerror("Save Error", f"Error saving log: {str(e)}")

    def send_data(self) -> None:
        """
        Send data from the `self.entry_send` input field to the serial port
        using `SerialManager`. Clears the entry field on successful send.
        Logs an error if not connected.
        """
        if self.is_connected:
            data_to_send: str = self.entry_send.get()
            if data_to_send:
                if self.serial_manager.send_data(data_to_send):
                    self.entry_send.delete(0, "end")
                # else: SerialManager already logs errors via callback
        else:
            self.log_message("Cannot send: Not connected.\n")

    def send_data_event(self, event: Any) -> None:
        """
        Callback for pressing Enter in the `self.entry_send` field.
        Calls `self.send_data()`.

        Args:
            event: The Tkinter event object (not used).
        """
        self.send_data()

    def clear_all(self) -> None:
        """
        Clear the text output area (`self.textbox_receive`) and all plot data
        (via `self.clear_plot_data()`).
        """
        if not self.copy_mode:  # Only change state if not in copy mode
            self.textbox_receive.configure(state="normal")

        self.textbox_receive.delete("1.0", "end")

        if not self.copy_mode:  # Restore state
            self.textbox_receive.configure(state="disabled")

        self.clear_plot_data()
        # Plot will be refreshed by its own update loop or next data.

    # --- Data Processing and Logging ---
    def process_incoming_data(self, message: str) -> None:
        """
        Process an incoming message string from `SerialManager`.
        Delegates parsing to `DataParser` and updates plot data.
        """
        self.log_message(message + "\n")  # Ensure newline for display
        
        try:
            # Delegate parsing to DataParser
            extracted_values = self.data_parser.parse_line(message)
            found_data = False

            for name, value in extracted_values.items():
                found_data = True
                if name not in self.plot_data_series:
                    self.plot_data_series[name] = deque(maxlen=MAX_DATA_POINTS)
                    self.plot_data_series[name].extend([0.0] * len(self.plot_time))
                    if DEBUG_PLOTTING:
                        print(f"Added new data series: {name}")

                if self.plot_enabled.get():
                    if DEBUG_PLOTTING:
                        print(f"Adding value {value} to series {name}")
                    self.plot_data_series[name].append(value)
            
            if found_data and self.plot_enabled.get():
                self.data_counter += 1
                self.plot_time.append(float(self.data_counter))

                for series_name, series_data in self.plot_data_series.items():
                    if len(series_data) < len(self.plot_time):
                        last_val: float = series_data[-1] if series_data else 0.0
                        series_data.append(last_val)

                self.new_plot_data_available = True
                if DEBUG_PLOTTING:
                    print(f"Added data point {self.data_counter}. Flag set: {self.new_plot_data_available}")
            
            elif not found_data and DEBUG_PLOTTING:
                 # Optional: print(f"No plot data patterns found in: '{message}'")
                 pass

        except Exception as e:
            if DEBUG_PLOTTING:
                print(f"Error processing data from: '{message}' - Error: {e}")

    def log_message(self, message: str) -> None:
        """
        Buffer incoming messages and update the text display (`self.textbox_receive`)
        efficiently in batches or after a short delay.
        Also logs all messages to LOG_FILE_PATH for external access.

        Args:
            message (str): The message string to log.
        """
        if not message:
            return

        # Log to file via LogManager
        # We don't need detailed error handling here as LogManager handles it internally (or prints to stderr)
        if hasattr(self, 'log_manager'):
             self.log_manager.log_to_file(message)
        else:
            # Fallback for early initialization or error state
             pass

        self.text_buffer.append(message)

        current_time: float = time.time()
        if len(self.text_buffer) >= TEXT_UPDATE_BATCH_SIZE or (
            current_time - self.last_text_update_time > 0.5
        ):
            if self.text_update_after:
                self.after_cancel(self.text_update_after)
                self.text_update_after = None
            self._process_text_buffer()
        elif self.text_update_after is None:
            self.text_update_after = self.after(100, self._process_text_buffer)

    def _process_text_buffer(self) -> None:
        """
        Process the buffered text messages and update the `self.textbox_receive`.
        """
        if not self.text_buffer:
            return

        full_message: str = "".join(self.text_buffer)
        self.text_buffer.clear()
        self.last_text_update_time = time.time()

        # Unlock textbox
        self.textbox_receive.configure(state="normal")
        
        insert_start_index: str = self.textbox_receive.index("end -1c")
        self.textbox_receive.insert("end", full_message)
        insert_end_index: str = self.textbox_receive.index("end -1c")

        # Apply highlighting via UIManager
        # Only highlight if message is reasonably small to avoid lag
        line_count: int = full_message.count("\n")
        if line_count < 20:
             self.ui_manager.apply_highlight_to_range(
                full_message.strip(), insert_start_index, insert_end_index
            )

        # Limit Scrollback
        total_lines_str: str = self.textbox_receive.index("end-1c").split(".")[0]
        if total_lines_str.isdigit():
            total_lines: int = int(total_lines_str)
            if total_lines > 5000:
                self.textbox_receive.delete("1.0", f"{total_lines - 4000}.0")

        self.textbox_receive.see("end")
        
        # Lock textbox again
        self.textbox_receive.configure(state="disabled")

    # --- Plotting Functions ---
    def toggle_plotting(self) -> None:
        """
        Called when the 'Enable Plotting' checkbox in `DisplayFrame` is clicked.

        Starts or stops the plot update loop based on the checkbox state
        and connection status.
        """
        if self.plot_enabled.get() and self.is_connected:
            if DEBUG_PLOTTING:
                print("Plotting enabled by user.")
            self.start_plot_update_loop()
        else:
            if DEBUG_PLOTTING:
                print("Plotting disabled by user or not connected.")
            self.stop_plot_update_loop()

    def start_plot_update_loop(self) -> None:
        """
        Start the periodic plot update loop if plotting is enabled,
        the app is connected, and a loop is not already running.
        """
        if self.plot_enabled.get() and self.is_connected:
            if self.plot_update_job is None:
                if DEBUG_PLOTTING:
                    print("Starting plot update loop.")
                self.plot_update_loop()  # Call immediately first time
        else:
            if DEBUG_PLOTTING:
                print("Not starting plot loop (not connected or not enabled).")

    def stop_plot_update_loop(self) -> None:
        """
        Stop the periodic plot update loop by cancelling the scheduled `after` job.
        """
        if self.plot_update_job is not None:
            if DEBUG_PLOTTING:
                print("Stopping plot update loop.")
            self.after_cancel(self.plot_update_job)
            self.plot_update_job = None

    def plot_update_loop(self) -> None:
        """
        Periodically calls `PlotManager.update_plot_display()` to refresh the plot.

        Schedules itself to run again after `PLOT_UPDATE_INTERVAL_MS` if
        plotting is still enabled and the app is connected.
        """
        if DEBUG_PLOTTING:
            print(
                f"Plot update loop running. Enabled: {self.plot_enabled.get()}, Connected: {self.is_connected}"
            )

        if self.plot_enabled.get() and self.is_connected:
            if len(self.plot_time) > 0:  # Only update if there's time data
                if DEBUG_PLOTTING:
                    print(
                        f"  Plot update loop: Calling plot_manager.update_plot_display with {len(self.plot_time)} points"
                    )
                if hasattr(self, "plot_manager") and self.plot_manager:
                    self.plot_manager.update_plot_display()
                self.new_plot_data_available = False
            elif (
                not self.new_plot_data_available and len(self.plot_time) == 0
            ):  # Force clear display if no data
                if hasattr(self, "plot_manager") and self.plot_manager:
                    self.plot_manager.update_plot_display()  # Will show an empty plot
            else:
                if DEBUG_PLOTTING:
                    print(
                        "  Plot update loop: No data points to plot yet, or flag not set."
                    )

            self.plot_update_job = self.after(
                PLOT_UPDATE_INTERVAL_MS, self.plot_update_loop
            )
        else:
            if DEBUG_PLOTTING:
                print("Plot loop stopping (disabled or disconnected).")
            self.plot_update_job = None

    def clear_plot_data(self) -> None:
        """
        Clears the application's internal plot data deques (`self.plot_time`,
        `self.plot_data_series`) and resets `self.data_counter`.
        Also calls `PlotManager.clear_plot_display_data()` to clear the visual plot.
        """
        if DEBUG_PLOTTING:
            print("App: Clearing plot data deques.")
        self.plot_time.clear()
        for series_data in self.plot_data_series.values():
            series_data.clear()
        # self.plot_data_series.clear() # Uncomment to also forget series names
        self.data_counter = 0

        if hasattr(self, "plot_manager") and self.plot_manager:
            self.plot_manager.clear_plot_display_data()


# --- Run the Application ---
if __name__ == "__main__":
    app: SerialSentinelApp = SerialSentinelApp()
    app.mainloop()
