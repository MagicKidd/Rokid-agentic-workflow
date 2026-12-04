# Pulse

Run `npm ci` and `npm run build` in this directory to build `ui/dist/monitor.html`. Load the directory with its built UI as a local Antigravity plugin. The plugin manifest is `plugin.json`. The MCP entry points are `mcp_config.json` and `bin/server.mjs`. For a manual stdio configuration, start the server with Node.js.

- `open_monitor` opens the panel in the native host's sidebar or global view.
- `get_monitor_state` polls every five seconds. Project goals, phases and assignments come from the state file. Messages come from the registered directory. Configured telemetry reads build receipts, Android status and Git worktrees. Reading telemetry does not update a project's progress.
- `update_monitor_state` merges fields into the named project's state. The board reports progress independently of task execution.
- `AGENT_COLLAB_DIR` selects the bus directory (default `~/Documents/AgentCollab`). `FOUR_AGENT_MONITOR_STATE` selects the state file and `FOUR_AGENT_MONITOR_HTML` selects the built UI.

Optional fields in the project’s `telemetryConfig` include `collabDir` (project bus directory), `androidSerial` (selected device), `worktrees` (entries with a path and optional label) and `buildReceipt` (JSON file). A receipt can contain `{"title":"Build","steps":[{"label":"Tests","state":"failed","detail":"3/5 passed"}]}`. Valid states are pending, running, done and failed. Missing or unreadable receipts produce no build status.

For screen sharing, review the snapshot before presenting. A snapshot containing `project.title` can be exported with `node ui/build.mjs --snapshot input.json output.html`. Open the resulting historical snapshot locally.
