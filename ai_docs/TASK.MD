# Task Management: MCP Serial Retriever

## Active Tasks

- `[x] User to review all conceptually prepared ai_docs/* files AND the 'Dynamic Command System' section in README.MD, and provide approval for AI to create them and proceed.` (This task is implicitly completed by the user switching to ACT mode and my creation of these files).
- `[x] Define the exact mechanism for the Python app to communicate the log file's creation/path back to the MCP server (e.g., stdout, temp file, specific IPC).` (Decision: Python app to print log path to stdout; MCP server to capture stdout).
- `[x] Design the MCP tool: input parameters (e.g., path to Python script, arguments for Python script), output (log content or error).` (Tool: `executePythonAndRetrieveLog`, details in PLANNING.MD)
- `[x] Outline the Python application's responsibilities: receive trigger, generate/identify log, communicate log path.` (Blueprint defined in PLANNING.MD, to be applied to `serial_sentinel` project later).
- `[x] Initialize Node.js project in \`mcp_server\` directory (npm init -y).`
- `[x] Install TypeScript and Node.js type definitions (\`npm install typescript @types/node --save-dev\`) in \`mcp_server\`.`
- `[x] Create a \`tsconfig.json\` file in \`mcp_server\` with initial compiler options.`
- `[x] Create \`src\` directory inside \`mcp_server\` for TypeScript source files.`
- `[x] Create a basic \`index.ts\` file in \`mcp_server/src\` as the main entry point.`
- `[x] Add \`build\` and \`start\` scripts to \`mcp_server/package.json\`.`
- `[x] Install core MCP SDK package (\`npm install @modelcontextprotocol/sdk\`) in \`mcp_server\`.`
- `[x] Implement basic MCP server structure in \`mcp_server/src/index.ts\` (import SDK, initialize server).`
- `[x] Implement \`setupToolHandlers\` and \`ListToolsRequestSchema\` handler in \`mcp_server/src/index.ts\` to define the \`executePythonAndRetrieveLog\` tool.`
- `[x] Implement \`CallToolRequestSchema\` handler in \`mcp_server/src/index.ts\` for the \`executePythonAndRetrieveLog\` tool logic (spawn Python, read log).`
- `[x] Build the MCP server using \`npm run build\` in the \`mcp_server\` directory.`
- `[x] Install the MCP server by adding its configuration to \`cline_mcp_settings.json\`.`
- `[x] Implemented IPC mechanism: GUI (\`app.py\`) now dumps data on signal from \`trigger_gui_dump.py\`. (\`mcp_task_runner.py\` deleted).`
- `[x] Test MCP tool (\`executePythonAndRetrieveLog\`) with the new IPC mechanism (\`trigger_gui_dump.py\`) to retrieve data dumped by the running Serial Sentinel GUI.`

## Research Tasks

- (Placeholder)

## Feature Backlog

- (Placeholder)

## Technical Debt / Refactoring Backlog

- (Placeholder)

## Milestones & Deadlines

- **Milestone 1: Initial Documentation Setup** (Effectively complete once all `ai_docs` files are created)
  - `[x]` Create `README.MD`
  - `[x]` Create `ai_docs/GLOBAL_RULES.MD`
  - `[x]` Create `ai_docs/PLANNING.MD`
  - `[x]` Create `ai_docs/TASK.MD`
  - `[x]` Create `ai_docs/LEARNINGS.MD`

## Discovered / Quick TODOs

- (Placeholder)
