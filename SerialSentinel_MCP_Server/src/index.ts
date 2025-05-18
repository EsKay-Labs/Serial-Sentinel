#!/usr/bin/env node
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
  McpError,
  ErrorCode,
} from "@modelcontextprotocol/sdk/types.js";
import { spawn } from "child_process";
import { readFile } from "fs/promises";
import * as path from "path"; // For resolving scriptPath if relative

class SerialRetrieverMcpServer {
  private server: Server;

  constructor() {
    this.server = new Server(
      {
        // ServerInfo
        name: "serial-retriever-mcp-server",
        version: "0.1.0",
        description:
          "MCP Server to trigger a Python script and retrieve its log output.",
      },
      {
        // ServerCapabilities
        capabilities: {
          resources: {
            // No resources defined initially
          },
          tools: {
            // No tools defined initially, will add 'executePythonAndRetrieveLog' later
          },
        },
      }
    );

    this.setupToolHandlers();

    // Error handling
    this.server.onerror = (error) => {
      console.error(`[MCP Error] ${error.name}: ${error.message}`);
      if (error.stack) {
        console.error(error.stack);
      }
    };

    process.on("SIGINT", async () => {
      console.log("SIGINT received, shutting down MCP server...");
      await this.server.close();
      process.exit(0);
    });

    process.on("SIGTERM", async () => {
      console.log("SIGTERM received, shutting down MCP server...");
      await this.server.close();
      process.exit(0);
    });
  }

  private setupToolHandlers() {
    this.server.setRequestHandler(ListToolsRequestSchema, async () => ({
      tools: [
        {
          name: "executePythonAndRetrieveLog",
          description:
            "Triggers the running Serial Sentinel GUI to dump its current serial data to a log file, then retrieves the content of that log file. Uses a file-based IPC mechanism.",
          inputSchema: {
            type: "object",
            properties: {
              timeoutMilliseconds: {
                type: "number",
                default: 30000, // Default timeout for the entire operation
                description:
                  "Maximum time in milliseconds to wait for the script to complete and log to be processed.",
              },
            },
            // No required properties, timeoutMilliseconds is optional with a default
            required: [],
          },
          // outputSchema will be defined by the CallTool handler's response
        },
      ],
    }));

    // Interface for type safety with tool arguments
    interface ExecutePythonAndRetrieveLogArgs {
      // scriptPath and scriptArgs are no longer inputs from the tool call
      timeoutMilliseconds?: number;
    }

    // Validator for the arguments
    const isValidToolArgs = (
      args: any
    ): args is ExecutePythonAndRetrieveLogArgs => {
      return (
        typeof args === "object" &&
        args !== null &&
        (args.timeoutMilliseconds === undefined ||
          typeof args.timeoutMilliseconds === "number")
      );
    };

    this.server.setRequestHandler(CallToolRequestSchema, async (request) => {
      if (request.params.name !== "executePythonAndRetrieveLog") {
        throw new McpError(
          ErrorCode.MethodNotFound,
          `Unknown tool: ${request.params.name}`
        );
      }

      if (!isValidToolArgs(request.params.arguments)) {
        throw new McpError(
          ErrorCode.InvalidParams,
          "Invalid arguments for executePythonAndRetrieveLog tool. Optional: timeoutMilliseconds (number)."
        );
      }

      const args = request.params.arguments;
      const timeoutMilliseconds = args.timeoutMilliseconds || 30000;

      // Determine project root dynamically. __dirname is .../SerialSentinel_MCP_Server/dist at runtime.
      const projectRoot = path.resolve(__dirname, "..", "..");

      // Construct paths relative to the project root
      const relativeScriptPath = path.join(
        projectRoot,
        "SerialSentinel_MCP_ClientScript",
        "trigger_gui_dump.py"
      );
      const relativePythonExecutable = path.join(
        projectRoot,
        "venv",
        "Scripts",
        "python.exe"
      );
      const scriptArgs: string[] = []; // No arguments needed for trigger_gui_dump.py

      try {
        const logContent = await new Promise<string>((resolve, reject) => {
          // path.resolve will correctly handle the already constructed absolute-like path
          const absoluteScriptPath = path.resolve(relativeScriptPath);
          const pythonExecutable = path.resolve(relativePythonExecutable); // Ensure this is also resolved

          const pythonProcess = spawn(
            pythonExecutable,
            [absoluteScriptPath, ...scriptArgs],
            {
              stdio: ["pipe", "pipe", "pipe"], // stdin, stdout, stderr
            }
          );

          let stdoutData = "";
          let stderrData = "";
          let timedOut = false;

          const timeoutId = setTimeout(() => {
            timedOut = true;
            pythonProcess.kill("SIGTERM"); // Attempt graceful termination
            // If it doesn't terminate, it might need SIGKILL after a short delay (not implemented here for simplicity)
            reject(
              new McpError(
                ErrorCode.InternalError, // Was ErrorCode.Timeout
                `Python script execution timed out after ${timeoutMilliseconds}ms. (Original Error: Timeout)`
              )
            );
          }, timeoutMilliseconds);

          pythonProcess.stdout.on("data", (data) => {
            stdoutData += data.toString();
          });

          pythonProcess.stderr.on("data", (data) => {
            stderrData += data.toString();
          });

          pythonProcess.on("error", (err) => {
            clearTimeout(timeoutId);
            // This 'error' event usually means the process could not be spawned,
            // e.g., 'python' command not found, or scriptPath is invalid.
            reject(
              new McpError(
                ErrorCode.InternalError, // Or a more specific error like SCRIPT_NOT_FOUND if distinguishable
                `Failed to start Python script: ${err.message}. Ensure 'python' is in PATH and script path is correct.`
              )
            );
          });

          pythonProcess.on("close", async (code) => {
            clearTimeout(timeoutId);
            if (timedOut) return; // Timeout already handled

            if (code !== 0) {
              reject(
                new McpError(
                  ErrorCode.InternalError, // SCRIPT_EXECUTION_ERROR
                  `Python script exited with code ${code}. Stderr: ${stderrData.trim()}`
                )
              );
              return;
            }

            const logFilePath = stdoutData.trim();
            if (!logFilePath) {
              reject(
                new McpError(
                  ErrorCode.InternalError, // LOG_PATH_NOT_RECEIVED
                  `Python script completed but did not output a log file path to stdout. Stdout: '${stdoutData}'`
                )
              );
              return;
            }

            try {
              // Ensure logFilePath is treated as absolute, or resolve if necessary.
              // Python script should output an absolute path.
              const content = await readFile(logFilePath, "utf-8");
              resolve(content);
            } catch (fileError: any) {
              if (fileError.code === "ENOENT") {
                reject(
                  new McpError(
                    ErrorCode.InternalError, // Was ErrorCode.NotFound - LOG_FILE_NOT_FOUND
                    `Log file not found at path: ${logFilePath}. Error: ${fileError.message} (Original Error: NotFound)`
                  )
                );
              } else {
                reject(
                  new McpError(
                    ErrorCode.InternalError, // LOG_FILE_READ_ERROR
                    `Error reading log file at ${logFilePath}: ${fileError.message}`
                  )
                );
              }
            }
          });
        });

        return {
          content: [{ type: "text", text: logContent }],
        };
      } catch (error: any) {
        if (error instanceof McpError) {
          // Re-throw McpError to be handled by the server's generic error handling
          // or return it in the MCP error format
          return {
            content: [{ type: "text", text: error.message }],
            isError: true,
            errorDetails: {
              // Optional: provide more structured error info
              code: error.code,
              name: ErrorCode[error.code] || "UnknownMcpErrorCode",
            },
          };
        }
        // For unexpected errors, wrap them
        console.error("Unexpected error in CallTool handler:", error);
        return {
          content: [
            {
              type: "text",
              text: `An unexpected internal server error occurred: ${
                error.message || error
              }`,
            },
          ],
          isError: true,
          errorDetails: {
            code: ErrorCode.InternalError, // Was ErrorCode.UnknownError
            name: "InternalError",
          },
        };
      }
    });
  }

  async run() {
    const transport = new StdioServerTransport();
    // The server.connect() method establishes the connection and starts listening.
    // It's an async operation, so we await its completion.
    await this.server.connect(transport);
    console.error(
      "Serial Retriever MCP Server running and connected via stdio."
    );
  }
}

const mcpServer = new SerialRetrieverMcpServer();
mcpServer.run().catch((error) => {
  console.error("Failed to start Serial Retriever MCP Server:", error);
  process.exit(1);
});
