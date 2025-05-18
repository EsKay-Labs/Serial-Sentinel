#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import datetime
import sys  # Added for stderr printing
from pathlib import Path
import tkinter  # Required for type hinting for 'app' instance if specific tkinter methods are used.

# Or from customtkinter import CTk if app is CTk instance and specific methods are needed.

# Determine Project Root dynamically
# __file__ is ipc_handler.py
# .parent is SerialSentinel_GUI/
# .parent.parent is the project root (e.g., mcp/ or SerialSentinel_Project/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# --- MCP IPC Configuration (Relative Paths) ---
IPC_BASE_DIR = PROJECT_ROOT / "ipc_temp"
MCP_SIGNAL_FILE = IPC_BASE_DIR / "dump_request.signal"
MCP_PATH_FILE = IPC_BASE_DIR / "last_dump_path.txt"
MCP_GUI_LOG_DIR = PROJECT_ROOT / "logs" / "gui_serial_dumps"  # New log location
MCP_POLLING_INTERVAL_MS = 500


class IPCHandler:
    def __init__(self, app_instance):
        """
        Initializes the IPC Handler.
        Args:
            app_instance: The main application instance (e.g., SerialSentinelApp).
                          Needed for 'after' scheduling, logging, and accessing UI elements.
        """
        self.app = app_instance
        self._mcp_trigger_job = None  # Stores the 'after' job ID

    def check_for_mcp_dump_trigger(self) -> None:
        """Checks for the MCP signal file and dumps serial data if found."""
        if MCP_SIGNAL_FILE.exists():
            try:
                # Determine original state based on copy_mode, avoid cget for setting
                # The textbox is 'normal' if in copy_mode, otherwise it's 'disabled'.
                was_originally_disabled = not self.app.copy_mode

                if was_originally_disabled:
                    self.app.textbox_receive.configure(
                        state="normal"
                    )  # Temporarily enable if it was disabled

                data_to_write: str = self.app.textbox_receive.get(
                    "1.0", "end-1c"
                )  # Read data

                if was_originally_disabled:
                    self.app.textbox_receive.configure(
                        state="disabled"
                    )  # Restore to disabled
                # If it was originally normal (due to copy_mode), it remains normal.

                # Generate timestamped log file name
                timestamp_str = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                gui_log_filename = f"gui_dump_{timestamp_str}.txt"
                full_gui_log_path = MCP_GUI_LOG_DIR / gui_log_filename

                # Ensure log directory exists
                MCP_GUI_LOG_DIR.mkdir(parents=True, exist_ok=True)

                # Write data to the new timestamped log file
                with open(full_gui_log_path, "w", encoding="utf-8") as f:
                    f.write(data_to_write)

                self.app.log_message(f"[MCP DUMP] Data dumped to {full_gui_log_path}\n")

                # Write the path of the new log file to the path file
                with open(MCP_PATH_FILE, "w", encoding="utf-8") as pf:
                    pf.write(
                        str(full_gui_log_path.resolve())
                    )  # resolve() for absolute path

                MCP_SIGNAL_FILE.unlink()  # Delete the signal file

            except Exception as e:
                self.app.log_message(
                    f"[MCP DUMP ERROR] Failed to process dump signal: {e}\n"
                )

        # Reschedule self
        if hasattr(
            self.app, "after"
        ):  # Check if app has 'after' method (for Tkinter/CustomTkinter)
            self._mcp_trigger_job = self.app.after(
                MCP_POLLING_INTERVAL_MS, self.check_for_mcp_dump_trigger
            )
        else:
            # Fallback or error if app instance doesn't support 'after' (e.g. for testing)
            print(
                "[IPCHandler Error] App instance does not support 'after' scheduling.",
                file=sys.stderr,
            )

    def start_mcp_trigger_polling(self) -> None:
        """Starts the periodic check for the MCP dump trigger file."""
        if self._mcp_trigger_job is None:
            if hasattr(self.app, "after"):
                self._mcp_trigger_job = self.app.after(
                    MCP_POLLING_INTERVAL_MS, self.check_for_mcp_dump_trigger
                )
            else:
                print(
                    "[IPCHandler Error] App instance does not support 'after' scheduling for polling.",
                    file=sys.stderr,
                )

    def stop_mcp_trigger_polling(self) -> None:
        """Stops the periodic check for the MCP dump trigger file."""
        if self._mcp_trigger_job is not None:
            if hasattr(self.app, "after_cancel"):
                self.app.after_cancel(self._mcp_trigger_job)
            self._mcp_trigger_job = None
