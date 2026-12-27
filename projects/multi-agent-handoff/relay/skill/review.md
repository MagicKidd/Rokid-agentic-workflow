# 阶段交接

统筹在项目目录用 `agent-handoff review 动作`，从标准输入给一个 JSON 对象。只在授权内调用。在统筹前台窗操作，受控收件轮读完原信后，回到前台登记。工具不读取聊天、不建窗、不发信。原件和公开回应留在本机，审核者只接收分给自己的那一份材料。

每次带 `task`、`stage`、`round` 三个字符串。项目由工作目录定位。换版换轮，重送同轮沿用请求号。

| 时机 | 动作与材料 |
|---|---|
| 正式分工 | `start` 带 `authorized:true`、主笔标识 `author`、原话 `original`、目标 `goal`、设计思路 `idea` 和专业重述 `instruction`。统筹先核对返回的待补清单，再按既有渠道开两个独立新窗。 |
| 交接前 | `prepare` 带 `version`、`candidate`、必要原意与边界 `limits` 和 `windows` 下的 `reverse`、`blackbox` 两个新窗标识。开工和交接两处都核查新增纠偏，确已检查才传 `checked:true`。 |
| 首判 | 只定向交付 `jobs` 里相应的一份。反审独立判断。黑箱先答系统题。按原件核实后，逐答用 `receive` 登记 `role`、`sender`、`request`、`version`、`text`。 |
| 复查旧错 | 返回 `next_job` 时交同一黑箱窗，再按该任务的角色和请求号收件。没有适用旧题则记录零题，不计通过。 |
| 决定与复验 | `decide` 汇总各自原答，获准核题才加 `release_questions:true`。统筹核查最终结果和相邻正常行为。`finish` 写入 `decision` 和 `verification`，已记录不等于已验收。 |

**题量。** 默认三问。需要时在开工的 `topics` 数组中选本阶段的 `design`、`implementation` 或 `verification`。只发问题和正常对照。实际案例留在本机，作为核题依据。项目题按任务与阶段匹配。相同题只发一次。失效时用同源 `retired_reason` 记原因，保留历史。新旧冲突时先核清，避免静默覆盖。

**补录。** 开工、交接、收尾都可带 `rows`，中途用 `note`。同源补缺。每条用 `source` 定位原件，配 `quote`、`response`、`response_source`，有后续更正另附 `later_correction` 和 `later_correction_source`。测试发现用 `kind:"review"` 和 `evidence`。统筹核准后加 `use`，含 `approved:true` 和 `question` 的 `id`、`revision`、`input`、`criterion`。有更正时 `use.reviewed_correction` 对齐更正出处。改判使用新来源。

**恢复。** `status` 查缺件。错版保持原答，核实后可用 `supplement` 附 `role` 和实际错版回信号 `rejected_reply`，定向补一份，再错交统筹。身份、来源、授权与实际发收须由统筹核实。发题后的有效题目或待核材料发生变化时，只对受影响的工作另开一轮，旧卷保留。收尾带来的新证据先登记，再复核。决定包按回信顺序列出角色和原答，核对实际版本与请求号。
