# Project Planning: MCP Serial Retriever

## Vision & Goals

To create an MCP server that provides a tool. This tool will trigger a specified Python application. The Python application will then identify the trigger, it will respond back with a log file creation, and the MCP server will read this log file and give Cline (the AI assistant) the data.

## AI Persona

Full-Stack Developer (Python & Node.js Integration Focus)

## Current Operational Mode

Step-by-step Mode

## Core Features & User Stories

- As a user, I want an MCP tool that can trigger a specific Python application.
- As a user, I want the Python application, when triggered, to generate or identify a log file.
- As a user, I want the Python application to communicate the path or availability of this log file back.
- As a user, I want the MCP tool to read the content of the identified log file.
- As a user (Cline), I want to receive the log file's content via the MCP server.

## Technology Stack

- **MCP Server:** Node.js (with TypeScript)
- **Triggered Application:** Python

## Architectural Overview (Initial Thoughts)

- The MCP server will expose a tool (e.g., `triggerPythonAndGetLog`).
- This tool will accept parameters such as the path to the Python script and any arguments it needs.
- The MCP server will use a child process (e.g., Node.js `child_process.spawn`) to execute the Python script.
- The Python script will perform its action (generating/finding a log file).
- **Communication of Log Path:** The Python script will communicate the log file's path back to the Node.js server by printing the absolute path of the log file to its standard output (stdout). The Node.js server will then capture this stdout stream. This is the chosen mechanism for its simplicity.
- Once the Node.js server has the log file path, it will read the file's content.
- The tool will then return the log content (or an error message if issues occur).

## MCP Tool Design: `executePythonAndRetrieveLog`

**Tool Name:** `executePythonAndRetrieveLog`

**Input Parameters:**

- `scriptPath` (string, required): The absolute or relative path to the Python script to be executed. The path will be resolved relative to a base directory configured in the MCP server for security, or a project-specific directory.
- `scriptArgs` (array of strings, optional, default: `[]`): An array of string arguments to pass to the Python script during execution.
- `timeoutMilliseconds` (number, optional, default: `30000`): The maximum time in milliseconds to wait for the Python script to complete and for its log output to be processed.

**Output Structure:**

- **On Success:**
  ```json
  {
    "success": true,
    "logContent": "<string containing the content of the log file>"
  }
  ```
- **On Failure:**
  ```json
  {
    "success": false,
    "error": {
      "type": "<ErrorType_ENUM>",
      "message": "<detailed error message string>"
    }
  }
  ```

**Error Types (`ErrorType_ENUM`):**

- `SCRIPT_NOT_FOUND`: The Python script specified by `scriptPath` could not be found.
- `SCRIPT_EXECUTION_ERROR`: The Python script executed but returned a non-zero exit code or produced an error on stderr.
- `TIMEOUT_ERROR`: The Python script execution or log retrieval exceeded the `timeoutMilliseconds`.
- `LOG_PATH_NOT_RECEIVED`: The Python script completed, but no log file path was printed to stdout as expected.
- `LOG_FILE_NOT_FOUND`: A log file path was received, but the file could not be found at that path.
- `LOG_FILE_READ_ERROR`: The log file was found, but an error occurred while trying to read its content.
- `UNKNOWN_ERROR`: An unexpected error occurred.

## Python Application Responsibilities (Target Blueprint)

The Python application (e.g., an entry point like `serial_sentinel/main.py`) will be responsible for the following to integrate with the `executePythonAndRetrieveLog` MCP tool:

1.  **Invocation & Configuration:**

    - Must be executable from the command line.
    - Must accept command-line arguments (e.g., using Python's `argparse` module) as passed by the `scriptArgs` parameter from the MCP tool. These arguments will dictate its operational parameters (e.g., serial port, baud rate, monitoring duration, log file naming conventions).

2.  **Core Task Execution & Log Generation/Identification:**

    - Perform its primary function (e.g., serial data monitoring and logging).
    - Generate a new log file containing the output of its operation or identify a relevant existing log file based on its execution context.
    - Ensure the log file is saved to a persistent location that the MCP server process can access.

3.  **Communication of Log File Path (via stdout):**
    - Upon successful completion and log file finalization, the application **must** print the **absolute and canonical path** to this log file to its standard output (stdout).
    - This path string should be the _only_ content printed to stdout on a successful run to simplify parsing by the MCP server.
    - In case of an internal error preventing successful log generation or identification, the application should print a descriptive error message to standard error (stderr) and exit with a non-zero status code. It must not print any path to stdout if it fails.

This blueprint defines the contract the Python application needs to fulfill. The existing `serial_sentinel` project will need to be reviewed and potentially refactored to meet these requirements, particularly the stdout communication of the log path.

## Research Questions & Findings

- (Placeholder for any research needed, e.g., best practices for robust child process management in Node.js, secure handling of file paths from external scripts).

## Constraints & Non-Functional Requirements (NFRs)

- The Python application must be executable from the command line.
- Error handling: The MCP server should gracefully handle cases where the Python script fails, the log file is not found, or file reading fails.
- Security: Consider implications if the Python script path or arguments are user-configurable (potential for command injection if not handled carefully). For now, assume these are fixed or trusted inputs.

## Tooling

- **Linters/Formatters:**
  - Node.js/TypeScript: ESLint, Prettier
  - Python: Pylint/Flake8, Black/Autopep8
- **MCPs (Potential):**
  - `@search:web` (for general research if needed by the AI during development)
  - (No other specific MCPs identified for the core functionality yet)

## Data Models (if applicable)

- N/A for now.

## Project-Specific Variables

- `pythonScriptPath`: (string) The absolute or relative path to the main Python application script to be triggered.
- `pythonScriptArgs`: (array of strings, optional) Arguments to pass to the Python script.
- `logFileIdentifierPattern`: (string, optional) If the Python script doesn't return an exact path but a pattern or a directory, how the MCP server should identify the correct log file.

## Decision Log Summary

- **2025-05-18:** Decided that the Python application will communicate the log file's path to the MCP server by printing the absolute path to `stdout`. The MCP server will capture this output. Rationale: Simplicity and directness for the initial implementation.
- **2025-05-18:** Designed the MCP tool `executePythonAndRetrieveLog` with input parameters (`scriptPath`, `scriptArgs`, `timeoutMilliseconds`) and a structured JSON output for success (logContent) and failure (error type and message).
- **2025-05-18:** Outlined the target responsibilities for the Python application, emphasizing command-line execution, argument-based configuration, log generation, and communication of the absolute log file path via stdout. This serves as a blueprint for the `serial_sentinel` app's integration.
- (Placeholder)

## Known Limitations

- (Placeholder)
