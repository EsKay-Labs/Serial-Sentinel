#!/usr/bin/env python3
import tkinter
import tkinter.font as tkFont
import customtkinter as ctk
import serial  # Keep for SerialException

import threading  # For type checking
import time  # For type checking
import re  # For type checking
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

import os  # Added for MCP file operations
from pathlib import Path  # Added for MCP file operations
import datetime  # Added for MCP timestamped log files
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
from .config import *
from .ipc_handler import IPCHandler  # New import
from .serial_manager import SerialManager
from .plot_manager import PlotManager
from .gui.connection_frame import ConnectionFrame
from .gui.display_frame import DisplayFrame
from .gui.appearance_frame import AppearanceFrame
from .utils import get_available_fonts, apply_appearance_mode_to_color

# Determine Project Root dynamically for app.py
# __file__ is app.py
# .parent is SerialSentinel_GUI/
# .parent.parent is the project root
PROJECT_ROOT_APP = Path(__file__).resolve().parent.parent

# Updated log file path for general app logging (relative to project root)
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
        self.view_mode: ctk.StringVar = ctk.StringVar(value="Both")
        # Font state
        self.available_fonts: List[str] = get_available_fonts()
        self.font_family: ctk.StringVar = ctk.StringVar(
            value=self.available_fonts[0] if self.available_fonts else "TkFixedFont"
        )
        self.font_size: ctk.IntVar = ctk.IntVar(value=DEFAULT_FONT_SIZE)
        self.font_bold: ctk.BooleanVar = ctk.BooleanVar(value=False)
        # Baud rate state
        self.selected_baud_rate: ctk.StringVar = ctk.StringVar(
            value=str(DEFAULT_BAUD_RATE)
        )
        # Color state
        self.color_palette_name: ctk.StringVar = ctk.StringVar(value=DEFAULT_PALETTE)
        self.current_colors: Dict[str, str] = {}
        self.current_selected_port: Optional[str] = (
            None  # Stores port selected via ConnectionFrame callback
        )

        # --- UI Layout ---
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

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

        Uses the font family, size, and bold status from the UI variables.
        Ensures font size is at least 6 and family is valid.

        Returns:
            ctk.CTkFont: The configured CTkFont object.
        """
        family: str = self.font_family.get()
        size: int = self.font_size.get()
        weight: str = "bold" if self.font_bold.get() else "normal"

        if size < 6:
            size = 6  # Ensure minimum font size
        if family not in self.available_fonts:
            family = self.available_fonts[0] if self.available_fonts else "TkFixedFont"
            self.font_family.set(family)  # Update UI var if fallback is used
        return ctk.CTkFont(family=family, size=size, weight=weight)

    def _get_color_from_palette(self, key: str) -> str:
        """
        Gets the appropriate color from the current palette based on light/dark mode.

        Args:
            key (str): The key for the color in the palette (e.g., "normal", "label").

        Returns:
            str: The hex color string.
        """
        palette: Dict[str, Any] = COLOR_PALETTES.get(
            self.color_palette_name.get(), COLOR_PALETTES[DEFAULT_PALETTE]
        )
        color_value: Any = palette.get(
            key, ("#000000", "#FFFFFF")
        )  # Default to black/white

        if isinstance(color_value, (list, tuple)) and len(color_value) == 2:
            # It's a (light_mode_color, dark_mode_color) tuple
            try:
                # Ensure elements are strings before passing to _apply_appearance_mode
                light_color = str(color_value[0])
                dark_color = str(color_value[1])
                resolved_color: str = apply_appearance_mode_to_color(
                    (light_color, dark_color)
                )

                if resolved_color.startswith("#"):
                    return resolved_color
                else:
                    print(
                        f"Warning: Resolved color '{resolved_color}' for key '{key}' is not hex. Using fallback."
                    )
                    # Fallback to one of the tuple colors based on current mode
                    return (
                        dark_color
                        if ctk.get_appearance_mode() == "Dark"
                        else light_color
                    )
            except Exception as e:
                print(
                    f"Error applying appearance mode for key '{key}': {e}. Using fallback."
                )
                # Fallback to one of the tuple colors based on current mode
                return (
                    str(color_value[1])
                    if ctk.get_appearance_mode() == "Dark"
                    else str(color_value[0])
                )
        elif isinstance(color_value, str):
            # It's a single color string, assume it's valid for both modes or mode-independent
            return color_value
        else:
            print(
                f"Warning: Invalid color definition for key '{key}' in palette '{self.color_palette_name.get()}'. Using default."
            )
            # Default CTk colors as a last resort
            return "#DCE4EE" if ctk.get_appearance_mode() == "Dark" else "#1F1F1F"

    # --- UI Update Functions ---
    def update_text_colors(self) -> None:
        """
        Update text tag colors in the receiving textbox based on the selected palette.

        Populates `self.current_colors` and configures tags in `self.textbox_receive`.
        """
        self.current_colors = {
            "normal": self._get_color_from_palette("normal"),
            "label": self._get_color_from_palette("label"),
            "number": self._get_color_from_palette("number"),
            "keyword_error": self._get_color_from_palette("keyword_error"),
            "keyword_warning": self._get_color_from_palette("keyword_warning"),
            "keyword_info": self._get_color_from_palette("keyword_info"),
            "timestamp": self._get_color_from_palette("timestamp"),
        }
        # Update tag configurations in the textbox
        if DEBUG_HIGHLIGHTING:
            print(f"Configuring tags with colors: {self.current_colors}")
        for tag_name, color in self.current_colors.items():
            try:
                self.textbox_receive.tag_config(tag_name, foreground=color)
            except Exception as e:
                print(f"Error configuring tag '{tag_name}' with color '{color}': {e}")

    def update_ui_state(self) -> None:
        """
        Enable/disable UI elements based on the current connection status.

        Delegates state changes to `ConnectionFrame` and `DisplayFrame` where appropriate,
        and manages states of app-level widgets like send button/entry.
        Stops plotting if disconnected and not in copy mode.
        """
        is_conn: bool = self.is_connected
        # conn_state is managed by ConnectionFrame
        disconn_state: str = "normal" if is_conn else "disabled"

        # Delegate connection widget state updates to ConnectionFrame
        if hasattr(self, "connection_ui"):
            self.connection_ui.set_widget_states(is_connected=is_conn)

        # App-level widgets that are still managed here
        self.button_send.configure(state=disconn_state)
        self.entry_send.configure(state=disconn_state)

        # Enable plot checkbox only if connected and view mode allows plot
        plot_checkbox_state = (
            disconn_state if self.view_mode.get() != "Text Only" else "disabled"
        )
        if hasattr(self, "display_ui") and hasattr(
            self.display_ui, "update_widget_states"
        ):
            self.display_ui.update_widget_states(
                plot_checkbox_state=plot_checkbox_state
            )

        # Stop plotting if disconnected
        if not is_conn and not self.copy_mode:
            self.stop_plot_update_loop()

    # --- Layout, Font, Color Changes ---
    def change_view(self, *args: Any) -> None:
        """
        Show/hide text and plot areas based on the radio button selection in `DisplayFrame`.

        Adjusts grid row weights and widget visibility for "Both", "Text Only",
        or "Plot Only" views. Stops plotting if switching to "Text Only".

        Args:
            *args: Variable arguments, typically from Tkinter event bindings (not used).
        """
        mode: str = self.view_mode.get()
        if DEBUG_PLOTTING:
            print(f"Changing view to: {mode}")

        # First hide text and plot areas
        self.textbox_receive.grid_forget()
        self.frame_plot.grid_forget()

        # The text control buttons always remain visible at the top

        if mode == "Both":
            # Configure rows for split view
            self.frame_right.grid_rowconfigure(1, weight=1)  # Text area
            self.frame_right.grid_rowconfigure(2, weight=1)  # Plot area
            # Place both widgets
            self.textbox_receive.grid(
                row=1, column=0, padx=0, pady=(0, 5), sticky="nsew"
            )
            self.frame_plot.grid(row=2, column=0, padx=0, pady=(0, 0), sticky="nsew")
        elif mode == "Text Only":
            # Configure rows for text only (maximize text area)
            self.frame_right.grid_rowconfigure(1, weight=1)  # Text area gets all weight
            self.frame_right.grid_rowconfigure(2, weight=0)  # Plot area gets no weight
            # Place only text widget
            self.textbox_receive.grid(
                row=1, column=0, rowspan=2, padx=0, pady=(0, 0), sticky="nsew"
            )
            # Ensure plotting is stopped if switching to text only
            self.stop_plot_update_loop()
        elif mode == "Plot Only":
            # Configure rows for plot only (maximize plot area)
            self.frame_right.grid_rowconfigure(1, weight=0)  # Text area gets no weight
            self.frame_right.grid_rowconfigure(2, weight=1)  # Plot area gets all weight
            # Place only plot widget
            self.frame_plot.grid(
                row=1, column=0, rowspan=2, padx=0, pady=(0, 0), sticky="nsew"
            )

        self.update_ui_state()

    def change_font(self, *args: Any) -> None:
        """
        Update the font of the text output area (`self.textbox_receive`).

        Called when font settings are changed in `AppearanceFrame`.
        Ensures font size is at least 6.

        Args:
            *args: Variable arguments, typically from Tkinter event bindings (not used).
        """
        try:
            new_size: int = self.font_size.get()
            if new_size < 6:
                new_size = 6
                self.font_size.set(new_size)
            new_font: ctk.CTkFont = self._get_current_font()
            self.textbox_receive.configure(font=new_font)
            print(
                f"Font changed to: {self.font_family.get()}, Size: {new_size}, Bold: {self.font_bold.get()}"
            )
        except ValueError:  # Catches if font_size.get() fails or similar
            print("Invalid font size entered.")
            self.font_size.set(DEFAULT_FONT_SIZE)  # Reset to default
            self.change_font()  # Retry with default
        except Exception as e:
            print(f"Error changing font: {e}")

    def apply_palette(self, *args: Any, initial_setup: bool = False) -> None:
        """
        Applies the selected color palette and re-highlights existing text.

        Called when the color palette is changed in `AppearanceFrame` or during initial setup.

        Args:
            *args: Variable arguments, typically from Tkinter event bindings (not used).
            initial_setup (bool, optional): If True, skips re-highlighting. Defaults to False.
        """
        print(f"Applying color palette: {self.color_palette_name.get()}")
        self.update_text_colors()
        if not initial_setup:
            self.reapply_highlighting()

    def reapply_highlighting(self) -> None:
        """
        Re-apply highlighting tags to all existing text in `self.textbox_receive`
        based on the current color palette.
        """
        if DEBUG_HIGHLIGHTING:
            print("Re-applying highlighting to existing text...")
        self.textbox_receive.configure(state="normal")
        # Get all text content
        all_text: str = self.textbox_receive.get("1.0", "end-1c")
        # Remove all existing highlight tags first
        for tag in ALL_HIGHLIGHT_TAGS:  # From config.py
            self.textbox_receive.tag_remove(tag, "1.0", "end")

        # Re-apply highlighting line by line
        start_index: str = "1.0"
        for line in all_text.splitlines(keepends=True):
            line_start_index = start_index
            line_end_index = f"{start_index}+{len(line)}c"
            # Apply highlighting logic to this specific line range
            self._apply_highlight_to_range(
                line.strip(), line_start_index, line_end_index
            )
            start_index = line_end_index

        self.textbox_receive.configure(state="disabled")
        if DEBUG_HIGHLIGHTING:
            print("Re-highlighting complete.")

    def _apply_highlight_to_range(
        self, text_chunk_content: str, start_index: str, end_index: str
    ) -> None:
        """
        Internal helper to apply highlighting logic to a given text range
        within `self.textbox_receive`.

        Args:
            text_chunk_content (str): The actual text content of the chunk (stripped).
            start_index (str): The Tkinter text index for the start of the chunk.
            end_index (str): The Tkinter text index for the end of the chunk.
        """
        if not text_chunk_content:
            return

        # Ensure current_colors is populated
        if not self.current_colors:
            self.update_text_colors()

        # Apply default tag first to the entire range
        actual_default_tag: str = "normal"
        self.textbox_receive.tag_add(actual_default_tag, start_index, end_index)
        if DEBUG_HIGHLIGHTING:
            print(
                f"Applied '{actual_default_tag}' from {start_index} to {end_index} for chunk: '{text_chunk_content}'"
            )

        # Apply specific tags
        patterns_tags: List[Tuple[str, str]] = [
            (
                r"\b([A-Za-z][A-Za-z0-9_]*)\s*:",
                "label",
            ),  # Any value label, more generic to match any data series name
            (r"\b-?\d+(\.\d+)?\b", "number"),
            (r"\b(error|fail)\b", "keyword_error"),
            (r"\b(warning|warn)\b", "keyword_warning"),
            (r"\b(info|debug|connected|disconnected)\b", "keyword_info"),
        ]

        # Store ranges that have been tagged to avoid double-tagging
        tagged_ranges = []

        for pattern, tag_name in patterns_tags:
            # Use re.finditer on the stripped content to find matches and their relative positions
            for match in re.finditer(
                pattern,
                text_chunk_content,
                re.IGNORECASE if tag_name.startswith("keyword") else 0,
            ):
                match_start_offset = match.start()
                match_end_offset = match.end()

                # Calculate absolute indices in the textbox
                absolute_match_start = f"{start_index}+{match_start_offset}c"
                absolute_match_end = f"{start_index}+{match_end_offset}c"

                # Check for overlaps
                is_overlapped = False
                if tag_name == "number":
                    for t_start, t_end, t_tag in tagged_ranges:
                        if self.textbox_receive.compare(
                            absolute_match_start, ">=", t_start
                        ) and self.textbox_receive.compare(
                            absolute_match_start, "<", t_end
                        ):
                            is_overlapped = True
                            if DEBUG_HIGHLIGHTING:
                                print(
                                    f"  Skipping number '{match.group(0)}' as it overlaps with tag '{t_tag}'"
                                )
                            break
                if is_overlapped:
                    continue

                # Apply the specific tag
                if DEBUG_HIGHLIGHTING:
                    print(
                        f"  Applying tag '{tag_name}' from {absolute_match_start} to {absolute_match_end} for match '{match.group(0)}'"
                    )
                # Remove default tag ONLY for the specific range being tagged
                self.textbox_receive.tag_remove(
                    actual_default_tag, absolute_match_start, absolute_match_end
                )
                self.textbox_receive.tag_add(
                    tag_name, absolute_match_start, absolute_match_end
                )
                # Record the tagged range
                tagged_ranges.append(
                    (absolute_match_start, absolute_match_end, tag_name)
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
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(text)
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

        Logs the message to the UI, then attempts to parse it for numeric data
        values (e.g., "Label: 123.45") to update plot data series.
        Sets `self.new_plot_data_available` if new data is found for plotting.

        Args:
            message (str): The incoming data line from the serial port.
        """
        self.log_message(message + "\n")  # Ensure newline for display
        try:
            # Generic pattern to match any value name and its numeric value
            value_matches = re.finditer(
                r"([A-Za-z][A-Za-z0-9_]*)\s*:\s*(-?\d+\.?\d*)", message
            )

            found_data: bool = False
            for match in value_matches:
                name: str = match.group(1).strip()
                try:
                    value: float = float(match.group(2))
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
                except (ValueError, TypeError) as e:
                    if DEBUG_PLOTTING:
                        print(f"Error converting value for {name}: {e}")

            if found_data and self.plot_enabled.get():
                self.data_counter += 1
                self.plot_time.append(float(self.data_counter))

                for series_name, series_data in self.plot_data_series.items():
                    if len(series_data) < len(self.plot_time):
                        last_val: float = series_data[-1] if series_data else 0.0
                        series_data.append(last_val)

                self.new_plot_data_available = True
                if DEBUG_PLOTTING:
                    print(
                        f"Added data point {self.data_counter}. Flag set: {self.new_plot_data_available}"
                    )
                    # print(f"Current data series: {list(self.plot_data_series.keys())}")
                    # print(f"Current data sizes: time={len(self.plot_time)}, series={[len(s) for s in self.plot_data_series.values()]}")
            elif not found_data and DEBUG_PLOTTING:
                print(f"No plot data patterns found in: '{message}'")

        except Exception as e:
            if DEBUG_PLOTTING:
                print(f"Error parsing plot data from: '{message}' - Error: {e}")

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

        # Log to file (general app log)
        try:
            # Ensure the log directory exists
            LOG_FILE_PATH.parent.mkdir(parents=True, exist_ok=True)

            # Ensure message ends with a single newline for the file
            processed_message = message.rstrip("\r\n") + "\n"
            with open(LOG_FILE_PATH, "a", encoding="utf-8") as f:
                f.write(processed_message)
        except Exception as e:
            # Print error to console, avoid calling log_message recursively
            # This print will go to actual stderr, not the GUI log_message
            print(
                f"[SerialSentinelApp] Critical error writing to main log file {LOG_FILE_PATH}: {e}",
                file=sys.stderr,
            )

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

        Handles enabling/disabling the textbox for updates, inserting text,
        applying highlighting to new text, limiting total lines, and scrolling.
        """
        if not self.text_buffer:
            self.text_update_after = None
            return

        self.last_text_update_time = time.time()
        self.text_update_after = None

        if not self.current_colors:  # Ensure colors are loaded
            self.update_text_colors()

        full_message: str = "".join(self.text_buffer)
        self.text_buffer = []

        was_disabled: bool = not self.copy_mode

        if was_disabled:
            self.textbox_receive.configure(state="normal")

        insert_start_index: str = self.textbox_receive.index("end -1c")
        self.textbox_receive.insert("end", full_message)
        insert_end_index: str = self.textbox_receive.index("end -1c")

        line_count: int = full_message.count("\n")
        if line_count < 20:  # Only highlight if message is reasonably small
            self._apply_highlight_to_range(
                full_message.strip(), insert_start_index, insert_end_index
            )

        total_lines_str: str = self.textbox_receive.index("end-1c").split(".")[0]
        if total_lines_str.isdigit():
            total_lines: int = int(total_lines_str)
            if total_lines > 5000:
                self.textbox_receive.delete("1.0", f"{total_lines - 4000}.0")

        self.textbox_receive.see("end")

        if was_disabled:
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
