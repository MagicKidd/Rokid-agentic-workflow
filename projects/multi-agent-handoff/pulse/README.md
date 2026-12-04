# Pulse

在本目录运行 `npm ci` 和 `npm run build`，构建 `ui/dist/monitor.html`。将带构建产物的本目录按 Antigravity 的本地插件方式接入。插件入口在 `plugin.json`，MCP 入口在 `mcp_config.json` 和 `bin/server.mjs`。若手工配置 stdio MCP，使用 Node.js 运行 `bin/server.mjs`。

- `open_monitor` 返回 Pulse 面板。原生宿主侧栏或全局入口打开面板。
- `get_monitor_state` 由面板调用，间隔 5 秒。项目总目标、阶段和分工来自项目状态文件；总线消息读本地登记目录；按项目显式配置读取构建回执、Android 设备和 Git 工作树。读取遥测不会写入或推断项目进度。
- `update_monitor_state` 合并指定项目的状态字段。更新看板和推进实际任务是两个动作。
- `AGENT_COLLAB_DIR` 指定总线目录，`FOUR_AGENT_MONITOR_STATE` 指定状态文件，`FOUR_AGENT_MONITOR_HTML` 可指定构建产物。缺省总线位置是 `~/Documents/AgentCollab`。现场投屏建议使用已审核快照，实时面板会读取配置范围内的真实数据。

如需展现脱敏的历史状态，先准备具有 `project.title` 的 Pulse 快照 JSON，再执行 `node ui/build.mjs --snapshot input.json output.html`。独立 HTML 标明「历史快照」，从文件即可打开。

## 项目遥测配置

在项目状态的 `telemetryConfig` 里按需设置以下字段。阶段与百分比来自状态文件中的项目字段。

| 字段 | 数据来源 |
| --- | --- |
| `collabDir` | 项目的总线目录。省略时使用总线根目录下对应登记项目。 |
| `buildReceipt` | 构建工具生成的 JSON 文件路径。文件形如 `{"title":"验证构建","steps":[{"label":"回归","state":"failed","detail":"3/5 通过"}]}`。状态值为 `pending`、`running`、`done` 或 `failed`。 |
| `androidSerial` | 需要检查的 Android 设备序列号。只显示该设备的状态。 |
| `worktrees` | 工作树列表，每项包含 `path` 和可选 `label`。显示 Git 实测的 HEAD 与改动状态。 |

构建回执缺失或无法解析时不展示构建状态。已知失败按生产回执显示。快照 HTML 只展示写入其中的快照字段。
