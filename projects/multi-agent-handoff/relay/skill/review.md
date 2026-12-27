# 阶段复核操作说明

统筹在已获授权的项目前台执行 `agent-handoff review <动作>`，通过标准输入传入 JSON。每次带相同的 `task`、`stage`、`round` 字符串。普通讨论无需派单。受控收件回合不能代替统筹前台。

## 第一次交接

1. 分工时补查历史纠偏，按现行客户端方法开两个独立新会话。核对项目、会话身份和可分享材料。黑箱和反审都能看到获准原话、目标、设计思想、候选和边界。原话及设计思想保持原语言，专业重述与执行指令用英文。历史答案、主笔自评、统筹猜测及未授权内容留在本机。
2. 交接前再查一次新增纠偏。调用 `launch`，一次登记和派发。除三项范围字段外，传入 `authorized:true`、`checked:true`、主笔会话号 `author`、`original`、`goal`、`idea`、`instruction`、`version`、`candidate`、`limits` 及两个已绑定的新会话号 `windows.blackbox` 和 `windows.reverse`。接收方须与统筹属于不同客户端角色。实习角色只能由负责人单独明确授权后按手工流程派发。
3. 接收方读自己的原件。回信摘要只填核对过的精确版本号，报告放在正文。每道题单独起一行，方括号中写原题号，空一格接结果、依据和缺口。系统题全部交齐才会把相关项目题发给同一黑箱。反审看不到题库。没有项目题记零题。
4. 可在 `launch` 或 `collect` 里给 `wait_seconds:180`，让统筹前台限时等回件并续派。可选范围 0 到 300 秒，默认立即返回。中断或超时后，前台用同一范围执行 `collect` 接续。核对 `delivery`、`read`、`received`、`issues`、`missing` 和 `wake`。送达不明或已读后长时间没有回信时，先查原编号。工具不会在后台监听聊天。
5. 回件齐后用 `decide` 取原答。统筹逐项核实内容，说明证据如何改变选择，或为何保留原方案。给出能区分两种结果的复验和正常对照。独立测试检查结果。用 `finish` 记录 `decision` 与 `verification`，保留未决项。记录决定不自动批准发布。

## 纠偏和恢复

开工、交接或收尾时可带 `rows`，中途用 `note`。每条保留 `source`、`quote`、`response`、`response_source`。测试发现用 `kind:"review"` 和 `evidence`。后续更正把 `later_correction` 与 `later_correction_source` 配对，核实后用 `use.reviewed_correction` 指向更正来源。已核准的相关题才加 `use.approved:true` 和 `use.question`，后者包含 `id`、`revision`、`input` 和 `criterion` 四个字符串。合并同题。失效题用同源 `retired_reason` 注明原因，改变判断另记来源。

- `status` 只读查缺件。同范围原样重送使用稳定请求号。错版或漏题先看原答，用 `supplement` 给出 `role` 及该角色在 `issues` 中的 `rejected_reply`，再用 `collect`。再次出错交统筹处理。
- 发题后有影响判断的新证据，保留旧卷，核对补录结果，为受影响的工作使用新轮次、新会话重新 `launch`。
- 手工兼容入口只用于手工轮次。`start` 登记授权和任务，`prepare` 固定候选与收件人。统筹自行投递任务，核对真实回信后用 `receive` 传 `role`、`sender`、`request`、`version`、`text`，按返回的 `next_job` 续发。同一轮不能混用手工收件和自动收件。
