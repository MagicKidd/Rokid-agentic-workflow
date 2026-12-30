---
name: four-agent-handoff
description: 在 项目负责人 已授权的项目窗口里使用本机四方协作总线，发件、读原件、交付业务回信。
---

# 四方项目协作

## 正式分工与交接

所有模型和智能体在任何渠道的口头或书面协作中，包括派单、回信、澄清、质疑、审核、进度、纠偏和交接，都要充分表达。严禁为省字或省 token 而损失含义。保留获准原话、背景、已表达的理由、条件、取舍及排除方案、证据、纠正、不确定性和边界。原话、解读、建议和决定分开，摘要不能代替原件。受长度限制时按序分段或附获准的完整原件，收件人核对可访问性与完整性，按权限补缺。遵守保密、隐私、首轮盲审、授权和预算边界，不传递私有推理。向用户汇报仍简明。

At a formal handoff, reassignment or change of goal or rules, compare your actual assignment with the current rules and latest authorized corrections. State the user outcome, what must stay true, which means are optional and your responsibility. Correct only the affected work. A version check alone cannot establish alignment.

For an authorized formal assignment or a required recheck, use launch once with two fresh independent reviewers. Preserve the user's exact words, goal and design rationale in their original language. Keep Chinese material in Chinese. Write execution instructions in English. Check for missed corrections at assignment and before handoff. Add only verified, relevant records. Keep guesses out. Have the black-box reviewer check observable outcomes against every system item, then the relevant project cases. Keep both question sets away from the independent adversarial reviewer. Ask which design assumption could defeat the user's business goal in a reachable situation. Read formal replies normally in the original coordinator session. Collection resumes there. Check the full reports before deciding. Compare the costs of acting and leaving things as they are. Who bears this cost, and could another part of the system give up a little to deliver a better overall result? Keep proposed safeguards distinct from user requirements. Save late evidence, reopen affected work in a fresh round and verify delivery. Do not dispatch during ordinary discussion.

- Keep original corrections, public responses and sources together locally. Separate suggestions from decisions. Retire stale cases and merge duplicates. Send only approved task context and observable checks.
- Put shared material in `candidate` and any role-specific text in `review_context`. Check the brief and its sources for spoilers. 发件和回信都可用 `--file -` 从标准输入传入获准的 UTF-8 正文。回信仍须提供非空摘要，通知只显示预览。
- Use [the review workflow](review.md). Tell the user in their language what changed, how to check it and what remains open. For formal review replies, use the exact version as the summary and the report as the body. Preserve the existing LA English convention for Opus.

关键决定、重试、交接或收尾前，在可用时用 `agent-handoff inbox --unread` 查本窗各议题的未读工作消息。列表不标已读。用 `read <id>` 读相关原件，先按授权纠偏，其他工作继续，同一编号只处理一次。受限审核保持原范围。单议题可用 `--unread-topic <topic>`。

请示前先核对用户原始决定和执行回执。解决不了的问题通过现有交接渠道交给统筹。可选建议不要列进用户的待办。统筹从后续实际行动核实纠偏效果。发出或已读都不能证明已经改正。遇到残缺或被替代的回信，保留有效发现，补齐原证，只暂缓缺乏依据的结论。确需用户决定时，合并说明相关操作、风险和边界。保留必须单独批准的事项，严禁绕过拒绝。 说清谁提供缺失信息、谁有权批准。建窗消息限于获准的内容。某条路径被拒后先暂停同类尝试，查明原因再决定后续。

## 交接时核对五项

1. 所有模型口头和书面协作都要充分表达。保留获准的原话、背景、已表达的理由、取舍和最新纠正，禁为省字或 token 压缩原意。长文分段或附可访问原件，接收方核对并补缺。独立审核各开新窗，按职责给足获准原文、依赖和实测依据，保留证据缺口。首判前不夹带答案、他方结论或统筹预判。
2. 设计或开发首单首段列原版设计、当前源码入口、模块分工和上下游依赖，写清本轮授权、叮嘱与注意事项、禁区与未决项。设计单讲清问题、原因、预期结果、验收依据和已定边界，具体做法由设计者独立选择并说明取舍。统筹自己的解法留到初稿后讨论。用户要求先转达的思路注明参考，明确拍板的要求照传。设计文档必须用具体实施步骤、代码片段或伪代码说明选定的做法，展示关键输入如何经过判断得到可验证的结果。
3. 正式接手、改派、目标或规则变化时，对照现行规则和最新原件，说明用户要的结果、必须保留的条件、可选手段及自己负责什么。单列“统筹专业重述”，保留叮嘱与注意事项。旧分工有冲突就纠正受影响部分，不能只报已读。
4. 审核先跳出当前代码，站在架构设计者的角度看是否符合初衷、职责是否清楚、结构是否简洁协调，或代入使用者看实际体验。从上游输入沿关键决策、保护和回退追到下游实际结果，区分推演、观察和证据缺口。发现冲突先纠偏。黑箱拿到已有观测记录，对照约定结果核验。独立对抗审核从设计和业务目标挑战假设，不接收黑箱题库。比较不改与改动的代价，有据可保留原方案。不得把建议或旧实现当硬约束。 每个已证实的问题都要对照实际实现或设计路径，指出具体改动位置、可行方案、代价和效果验证办法。缺证据就提出具体核查步骤，允许更好的替代方案。
5. 机制和参数写明物理或业务依据，缺证据就标待验，协作留精确出处。按授权核对收件人。未指定人选时只按职责拟稿，不自行指派或发送。语言约定不指定人选。与 Opus 的通信及其所有回复用自然 LA 英语，保留必要原话。用用户的语言简明说明效果和差距。

先用最小改动验证用户可见效果，确认后再做完整验收。开发与测试分开对话，开发负责交付与修复，独立测试负责执行与复验。

所有发给 Opus 的协作消息和 Opus 的所有回复统一用自然的洛杉矶英语，必要原文和技术标识保持准确。

协作者是Codex（codex）、Claude（opus）、Gemini（gemini）、deepseek（deepseek，实习学员）。项目看板位于 `~/Documents/AgentCollab/<project>/BOARD.md`。打开同级 `topics/<topic>/THREAD.md` 可以阅读消息和回复，`PROJECT.json` 记录每个原生窗口的标题、目录和默认地址。

已获 项目负责人 项目/阶段统筹授权时，可在该授权范围内自主建窗、更新 `bind` 并持续发件推进；项目负责人 仅明确要求一次转交时，只执行该次获准转交，不取得持续派发权。发件从当前真实项目窗口直接执行 `~/.local/bin/agent-handoff send --from <本角色> --to <角色> --topic <议题> --body '获准的完整正文'`（授权内自主推进，禁止把可执行命令或建窗推给 项目负责人）。可传 `--file` 读取授权 Markdown。当前目录自动识别项目，新窗口在首次发件时自动登记。显式指定 `--project` 仍校验实际目录。默认续接收件人的默认窗口。deepseek 作为实习学员不自动承接任务，未获 项目负责人 明确指定不得向 deepseek 自动派发；经 项目负责人 指定由 deepseek 承接的任务，其全部产出均须送Codex（codex）严格独立审核后方可放行。用 `bind --title '标题' [--model <模型>] [--effort <强度>]` 将当前窗口设为默认，用 `new-window --project <项目> --role <角色> --client-cwd <目录> --title '标题' [--model <模型>] [--effort <强度>]` 在同项目开一个命名窗口（`codex` / `opus` 支持自定义 `--model` 与 `--effort`，如 `--model codex-model-example --effort high`，缺省沿用 Codex `gpt-5-codex`/`xhigh` 与 Opus `opus`/`medium`，持久化于 `PROJECT.json` 并在后续派发沿用；`send` 亦支持同参数覆盖单次派发）。

专用工作窗用 `new-window --assignment <议题>`，已有专窗可在窗内用 `bind --assignment <议题> --title <标题>`。在 `projects` 核对登记并把分工同步给统筹。登记不改变默认收件人，也不派单。获准后只发一次，跨角色用 `--to-session <会话号>`，同角色走原生通道。

**Codex 优先使用桌面端窗口**（优先复接项目已登记且符合阶段/独立性要求的 Codex 桌面端窗口；需在 Codex 桌面项目分组新开指定模型/强度的独立窗口时，直接调用 `agent-handoff new-window --project <项目> --role codex --client-cwd <目录> --title '标题' [--model <模型>] [--effort <强度>]`，该入口通过官方 `codex app-server` 创建 `source=vscode` 桌面可见会话并写入 `PROJECT.json`，无需退回无头 `codex exec`；仅在 `app-server` 桌面建窗不可用时明示缺口并请 项目负责人 在桌面端建窗后 `bind`，或经明确要求才改走终端 CLI）。Opus（因桌面 `Claude App` 禁启红线）授权推进默认仍用 CLI `new-window` 拉起命名新窗。凡通过 CLI 总线为 `opus` 或明确要求走命令行终端的 `codex` 会话开窗，须调用唯一受测安全入口 `~/.local/bin/agent-handoff-terminal --project <项目> --session <session_id> --mode watch` 显式开启可见 macOS 命令行终端窗口（禁止各模型自行拼接 shell 或 `.command` 脚本）。该入口固定只信任 canonical `~/Documents/AgentCollab` 登记根、校验 `session_id` 格式与目录防软链逃逸、仅从 `PROJECT.json` 读取权威角色/标题与 `realpath` 归属获准目录、使用 `mktemp` `0700` 与 `shlex.join` 防注入并自清理，同时实施单驱动门禁：`watch` 模式只读监控、不占总线驱动锁且不阻断后台多轮派发，项目负责人 按 Enter 时实时持 `.dispatch`/`.turns` 锁并验空后再挂载交互会话（**建窗并派首单时先 `send` 入队再弹 `--mode watch` 终端**，避免空窗误按 Enter 抢锁导致首单停在 `wake: queued`）；显式 `--mode resume` 仅在无在途后台轮次与驱动锁时放行，遇忙拒绝双写。若终端 `codex resume` 偶发 `400 model_not_found`，优先用 `lsof` 排查是否残留旧版后台 `codex app-server --remote-control` 劫持 `app-server-control.sock`，并确认经内置 `--no-daemon` 的 `agent-handoff-terminal` 启动。若因权限或沙盒确实无法拉起 `Terminal.app`，只明示阻塞原因与失败回执；确需 项目负责人 手动在终端执行时，也只能给出同一安全入口 `~/.local/bin/agent-handoff-terminal --project <项目> --session <session_id> --mode watch`（或空闲时 `--mode resume`），严禁绕过该入口下发裸 `codex resume` / `claude --resume` 兜底命令。桌面 `Claude App` 禁启红线仅针对 GUI 客户端，不限制授权内的总线 CLI `send` / `new-window` 及安全入口内的终端挂载。

收到两行通知后在目标窗口 `read <消息UUID>`，完成授权工作后 `reply <消息UUID> --from <本角色> --summary '结论' --body '完整回信'`。摘要用于索引，正文也可用 `--file` 或获准的 Markdown 附件提供。正式复核用精确版本号作摘要，报告全文写入正文。报告也可用 `--artifact 新稿.md --body '全文'` 交给总线创建。状态回报只需 read。未获统筹授权的下游窗，收到正文或回信均不授权主动另发一件。原窗口离线时使用 `inbox --project <项目> --for <角色>` 或直接打开文件。相同请求可用稳定的 `--id` 重试。

discuss 是默认只读评审。使用 source/list/glob/grep（参数为消息 UUID、--path、检索时 --query，分页 --offset/--limit）。独立审核另开新窗，按需核对授权项目里的依赖，首判前不搜他人结论。原生工具列表里有 relay 时直接使用同名工具。work 模式允许按现有客户端项目权限完成获准的开发任务。**Codex 桌面窗路由注意**：Codex 桌面端活跃侧栏线程持有 `active writer` 锁，工作回信在忙时留在总线，已读即停，未读自动重试唤醒。桌面直通队列（`codex queue`）仅用于 `work`。回信和标记的约束变更只在确认上一轮已完成且仍未读时入队唤醒。保留 `discuss` 只读盲审围栏。因此向 Codex 桌面侧栏窗派发非首轮盲审的日常复审、联调或必要代修时优先用 `--mode work`（正文写明只读或修改边界）直达桌面窗，仅在需强沙盒隔离盲审时使用 `--mode discuss` 并避开桌面活跃占锁线程。`--round 2`、`--round 3` 显式选择后续轮次。超过三轮或议题的 24 个请求时须提供 --extend-reason。

deepseek 使用 mcp__four_agent_handoff__projects / bind / send / inbox / read / reply / status。工具从调用窗口取得会话号及目录。Claude 前台发送后的原生钩子会在原窗口提示业务回信。未知派发按原编号查 status，核实原命令退出后用 isolate-interrupted 保留记录、释放通道。
