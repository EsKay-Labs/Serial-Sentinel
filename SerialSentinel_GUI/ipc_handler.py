#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Inter-Process Communication (IPC) handler for MCP integration.

This module implements a file-based IPC mechanism that allows the MCP server
to request serial data dumps from the GUI. The handler polls for signal files
and generates timestamped log files containing the current serial buffer.

The IPC flow:
1. MCP server creates dump_request.signal file
2. GUI detects signal via polling (500ms interval)
3. GUI dumps textbox content to timestamped log file
4. GUI writes log path to last_dump_path.txt
5. MCP server reads log file and returns content

Configuration:
    IPC_BASE_DIR: Directory for IPC signal files (ipc_temp/)
    MCP_SIGNAL_FILE: Signal file path (ipc_temp/dump_request.signal)
    MCP_PATH_FILE: Path file for last dump (ipc_temp/last_dump_path.txt)
    MCP_GUI_LOG_DIR: Directory for dump logs (logs/gui_serial_dumps/)
    MCP_POLLING_INTERVAL_MS: Polling interval in milliseconds (500)
"""
from __future__ import annotations

from typing import Optional, Protocol, Any
import datetime
import sys
from pathlib import Path
import tkinter

# Or from customtkinter import CTk if app is CTk instance and specific methods are needed.

# Determine Project Root dynamically
# __file__ is ipc_handler.py
# .parent is SerialSentinel_GUI/
# .parent.parent is the project root (e.g., mcp/ or SerialSentinel_Project/)
PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent

# --- MCP IPC Configuration (Relative Paths) ---
IPC_BASE_DIR: Path = PROJECT_ROOT / "ipc_temp"
MCP_SIGNAL_FILE: Path = IPC_BASE_DIR / "dump_request.signal"
MCP_PATH_FILE: Path = IPC_BASE_DIR / "last_dump_path.txt"
MCP_GUI_LOG_DIR: Path = PROJECT_ROOT / "logs" / "gui_serial_dumps"
MCP_POLLING_INTERVAL_MS: int = 500


class AppProtocol(Protocol):
    """Protocol defining the required interface for the app instance.
    
    This allows for proper type checking while avoiding circular imports.
    """
    copy_mode: bool
    textbox_receive: Any  # CTkTextbox or tkinter.Text
    
    def log_message(self, message: str) -> None: ...
    def after(self, ms: int, func: Any) -> str: ...
    def after_cancel(self, id: str) -> None: ...



class IPCHandler:
    """Handles file-based IPC for MCP server integration.
    
    This class implements a polling mechanism that periodically checks for
    signal files created by the MCP server. When a signal is detected, it
    dumps the current serial buffer to a timestamped log file.
    
    Attributes:
        app: The main application instance (SerialSentinelApp)
        _mcp_trigger_job: Tkinter 'after' job ID for polling, None if not running
        
    Example:
        >>> handler = IPCHandler(app_instance)
        >>> handler.start_mcp_trigger_polling()
        >>> # ... MCP server triggers dump ...
        >>> handler.stop_mcp_trigger_polling()
    """
    
    def __init__(self, app_instance: AppProtocol) -> None:
        """Initialize the IPC Handler.

        Args:
            app_instance: The main application instance (e.g., SerialSentinelApp).
                Must implement AppProtocol (has after(), log_message(), etc.)
        """
        self.app: AppProtocol = app_instance
        self._mcp_trigger_job: Optional[str] = None  # Stores the 'after' job ID

    def check_for_mcp_dump_trigger(self) -> None:
        """Check for MCP signal file and dump serial data if found.
        
        This method is called periodically (every MCP_POLLING_INTERVAL_MS).
        If the signal file exists, it:
        1. Reads the textbox content
        2. Writes it to a timestamped log file
        3. Writes the log path to last_dump_path.txt
        4. Deletes the signal file
        5. Reschedules itself for the next check
        
        The textbox state is temporarily enabled if needed to read content,
        then restored to its original state.
        
        Raises:
            Exception: If file I/O fails, logs error and continues polling
        """
        if MCP_SIGNAL_FILE.exists():
            try:
                # Determine original state based on copy_mode, avoid cget for setting
                # The textbox is 'normal' if in copy_mode, otherwise it's 'disabled'.
                was_originally_disabled: bool = not self.app.copy_mode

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
                timestamp_str: str = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                gui_log_filename: str = f"gui_dump_{timestamp_str}.txt"
                full_gui_log_path: Path = MCP_GUI_LOG_DIR / gui_log_filename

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
        """Start the periodic check for the MCP dump trigger file.
        
        Begins polling for signal files every MCP_POLLING_INTERVAL_MS (500ms).
        Safe to call multiple times - will not create duplicate polling jobs.
        
        Example:
            >>> handler = IPCHandler(app)
            >>> handler.start_mcp_trigger_polling()
        """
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
        """Stop the periodic check for the MCP dump trigger file.
        
        Cancels the scheduled polling job and clears the job ID.
        Safe to call even if polling is not active.
        
        Example:
            >>> handler.stop_mcp_trigger_polling()
        """
        if self._mcp_trigger_job is not None:
            if hasattr(self.app, "after_cancel"):
                self.app.after_cancel(self._mcp_trigger_job)
            self._mcp_trigger_job = None

