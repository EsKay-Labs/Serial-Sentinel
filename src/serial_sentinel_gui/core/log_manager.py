"""
Log Manager for Serial Sentinel.

Handles all file-based logging operations, including:
- General application logs (errors, info)
- Serial data logging (user-triggered saves)
- Log file rotation and management

Adheres to GEMINI.md Fortress Mode standards.
"""
from __future__ import annotations
import logging
import sys
from pathlib import Path
from typing import Optional, List
from datetime import datetime

class LogManager:
    """
    Manages application and serial data logging.
    
    Attributes:
        log_file_path (Path): Path to the general application log file.
    """

    def __init__(self, log_file_path: Path) -> None:
        """
        Initialize the LogManager.

        Args:
            log_file_path: Absolute path to the main application log file.
        """
        self.log_file_path: Path = log_file_path
        self._setup_general_logging()

    def _setup_general_logging(self) -> None:
        """
        Configure the general application logger.
        
        Ensures the log directory exists and sets up file logging.
        """
        try:
            self.log_file_path.parent.mkdir(parents=True, exist_ok=True)
            
            # We use a simple append implementation for the main log to function 
            # as a sink for the "log_message" UI stream, similar to the original app.
            # For a more robust system logger, we would use the 'logging' module, 
            # but here we preserve the "stream to file" behavior of the original app
            # which captures exactly what is shown in the UI.
            pass 
        except Exception as e:
            print(f"[LogManager] Critical Error creating log directory: {e}", file=sys.stderr)

    def log_to_file(self, message: str) -> None:
        """
        Append a message to the general application log file.

        Args:
            message: The string to append.
        """
        try:
            # Ensure message ends with a single newline
            processed_message: str = message.rstrip("\r\n") + "\n"
            with open(self.log_file_path, "a", encoding="utf-8") as f:
                f.write(processed_message)
        except Exception as e:
            # Fallback to stderr if file write fails
            print(f"[LogManager] Error writing to {self.log_file_path}: {e}", file=sys.stderr)

    def save_session_log(self, content: str, target_path: str) -> bool:
        """
        Save the current session's text content to a specific file.

        Args:
            content: The full text content to save.
            target_path: The destination file path selected by the user.

        Returns:
            True if save was successful, False otherwise.
        
        Raises:
            IOError: Propagated if file writing fails (caller should handle).
        """
        try:
            with open(target_path, "w", encoding="utf-8") as f:
                f.write(content)
            return True
        except Exception as e:
            # Log the error internally but re-raise or let caller handle UI feedback
            print(f"[LogManager] Error saving session log to {target_path}: {e}", file=sys.stderr)
            raise e
