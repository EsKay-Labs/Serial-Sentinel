#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import time
from pathlib import Path

# Determine Project Root dynamically
# __file__ is trigger_gui_dump.py
# .parent is SerialSentinel_MCP_ClientScript/
# .parent.parent is the project root (e.g., mcp/ or SerialSentinel_Project/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# --- IPC File Configuration (Relative Paths) ---
IPC_BASE_DIR = PROJECT_ROOT / "ipc_temp"
MCP_SIGNAL_FILE = IPC_BASE_DIR / "dump_request.signal"
MCP_PATH_FILE = IPC_BASE_DIR / "last_dump_path.txt"

# --- Timeouts ---
GUI_RESPONSE_TIMEOUT_SECONDS = 15  # How long to wait for GUI to process signal
PATH_FILE_TIMEOUT_SECONDS = (
    5  # How long to wait for path file after signal is processed
)


def main():
    # Ensure IPC directory exists (it should have been created by Cline)
    if not IPC_BASE_DIR.exists():
        print(f"Error: IPC directory {IPC_BASE_DIR} does not exist.", file=sys.stderr)
        sys.exit(1)

    # 1. Create the signal file
    try:
        with open(MCP_SIGNAL_FILE, "w", encoding="utf-8") as f:
            f.write("request_dump")  # Content doesn't really matter, existence does
        print(f"Signal file {MCP_SIGNAL_FILE} created.", file=sys.stderr)
    except Exception as e:
        print(
            f"Error: Could not create signal file {MCP_SIGNAL_FILE}: {e}",
            file=sys.stderr,
        )
        sys.exit(1)

    # 2. Wait for the signal file to be deleted by the GUI
    start_time = time.time()
    signal_processed = False
    print(
        f"Waiting for GUI to process signal (max {GUI_RESPONSE_TIMEOUT_SECONDS}s)...",
        file=sys.stderr,
    )
    while time.time() - start_time < GUI_RESPONSE_TIMEOUT_SECONDS:
        if not MCP_SIGNAL_FILE.exists():
            signal_processed = True
            print("Signal file processed by GUI.", file=sys.stderr)
            break
        time.sleep(0.2)  # Poll every 200ms

    if not signal_processed:
        print(
            f"Error: Timeout waiting for GUI to process signal file {MCP_SIGNAL_FILE}.",
            file=sys.stderr,
        )
        # Clean up our own signal file if it still exists
        if MCP_SIGNAL_FILE.exists():
            try:
                MCP_SIGNAL_FILE.unlink()
            except Exception:
                pass  # Ignore cleanup error
        sys.exit(1)

    # 3. Wait for the path file to appear and read its content
    start_time = time.time()
    log_file_path_str = None
    print(
        f"Waiting for path file {MCP_PATH_FILE} (max {PATH_FILE_TIMEOUT_SECONDS}s)...",
        file=sys.stderr,
    )
    while time.time() - start_time < PATH_FILE_TIMEOUT_SECONDS:
        if MCP_PATH_FILE.exists():
            try:
                with open(MCP_PATH_FILE, "r", encoding="utf-8") as pf:
                    log_file_path_str = pf.read().strip()
                if log_file_path_str:
                    print(
                        f"Path file found. Log path: {log_file_path_str}",
                        file=sys.stderr,
                    )
                    # Optionally, delete the path file after reading, or let GUI manage it
                    # For now, let's leave it, GUI will overwrite it next time.
                    break
                else:
                    # Path file exists but is empty, wait a bit more
                    print("Path file is empty, waiting...", file=sys.stderr)
            except Exception as e:
                print(f"Error reading path file {MCP_PATH_FILE}: {e}", file=sys.stderr)
                # Don't exit immediately, try again until timeout
        time.sleep(0.2)

    if not log_file_path_str:
        print(
            f"Error: Timeout or error reading log file path from {MCP_PATH_FILE}.",
            file=sys.stderr,
        )
        sys.exit(1)

    # 4. Print the log file path to stdout for the MCP tool
    sys.stdout.write(log_file_path_str + "\n")
    sys.stdout.flush()
    print(f"Successfully retrieved log path: {log_file_path_str}", file=sys.stderr)
    sys.exit(0)


if __name__ == "__main__":
    main()
