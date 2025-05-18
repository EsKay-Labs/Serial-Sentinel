#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Main entry point for the SerialSentinel GUI application.
This script is intended to be run via desktop shortcuts or launchers.
"""

import sys
import os

# Add project root to sys.path to allow relative imports within the package
# when this script is run with 'python -m serial_sentinel.main'
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Assuming app.py is in the same directory (serial_sentinel)
# and defines SerialSentinelApp.
# Using absolute import now that project_root is in sys.path
from SerialSentinel_GUI.app import SerialSentinelApp  # Updated package name
import datetime  # For error logging
import traceback  # For error logging


def main_gui():
    """
    Main function to launch the SerialSentinel GUI application.
    """
    try:
        app = SerialSentinelApp()
        app.mainloop()
    except Exception as e:
        # Log errors to a file, useful if pythonw.exe suppresses console output
        error_log_path = os.path.join(
            project_root, "gui_launch_error.log"
        )  # Log in project root
        try:
            with open(error_log_path, "a", encoding="utf-8") as error_log:
                error_log.write(f"Timestamp: {datetime.datetime.now().isoformat()}\n")
                error_log.write(f"Error launching SerialSentinelApp: {str(e)}\n")
                error_log.write(traceback.format_exc() + "\n\n")
            print(
                f"CRITICAL ERROR launching GUI. Details logged to {error_log_path}",
                file=sys.stderr,
            )
        except Exception as log_e:
            print(
                f"CRITICAL ERROR launching GUI (and also failed to write to error log {error_log_path}): {str(e)}",
                file=sys.stderr,
            )
            print(f"Error logging exception: {str(log_e)}", file=sys.stderr)

        # Also print to stderr if possible (e.g. if run with python.exe)
        print(f"Error launching SerialSentinelApp: {e}", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)


if __name__ == "__main__":
    main_gui()
