<p align="center">
  <a href="README.md">English</a> · <b>简体中文</b> · <a href="#一四套模型专属工程规则单工具可直接用">四模型工程规则</a> · <a href="#二写码与审查彻底分窗抓出同会话盲区">跨会话独立审查</a> · <a href="#三mac-多客户端自动派单与-pulse-进度面板">本机自动交接与看板</a> · <a href="#适用范围与已知限制">适用范围与限制</a>
</p>

# Agentic Coding Workflow

**把“单个 AI 写代码的工程规矩”和“多个 AI 分工写码、交叉审代码”落成现成可用的规则文件与本机自动化工具。**

用 AI 写稍微复杂一点的真实项目，通常会卡在三个很具体的地方：
1. **默认提示词管不住工程动作**：模型没查清旧锁或默认配置在防什么就直接删改、到处塞满多余的判空和碎函数、或者离线 mock 单测一绿就当成真实环境验证通过。
2. **同一个对话窗口“自己写码、自己审码”，查不出自己的漏想**：审查和写码共用同一个上下文时，模型会顺着写码时的隐含假设往下走，很难发现自己没考虑到的边界条件。
3. **同时开多个模型互补时，全靠人肉复制粘贴传话**：比如用 Codex 写主线代码、用 Claude Opus 审架构挑刺、用 Gemini 做统筹排障——手工在几个窗口之间来回粘代码、粘反馈不仅费事，还常把前一个模型的自我解释一并粘过去，带偏独立审稿。

这个仓库把日常做复杂工程沉淀下来的方案拆成**三层可独立使用的部分**，按你手头的工具选用即可：

| 你能直接拿来干什么 | 需要什么环境 | 怎么直接用 |
| --- | --- | --- |
| **1. 给单个 AI 立工程规矩**<br>四份针对 **Codex、Claude Code、Gemini、DeepSeek** 分别编写的 `AGENTS.md` / `CLAUDE.md` 工程规则 | 纯 Markdown 文件，不限操作系统，单开任何一个工具都能用 | 直接复制下节对应模型的规则文件放进项目目录（见[四模型规则对比与原文摘录](#一四套模型专属工程规则单工具可直接用)） |
| **2. 在现有工具里引入“写码与盲审分窗”流程**<br>把实现会话与两个独立只读审查会话拆开（内置 12 项通用黑箱检查清单 + 无题库挑刺规程） | 支持 `SKILL.md` 的编程客户端 | `npx skills add MagicKidd/agentic-coding-workflow`（安装自包含的 [`skills/multi-agent-handoff/SKILL.md`](skills/multi-agent-handoff/SKILL.md)） |
| **3. 在同一台 Mac 上免复制粘贴联动四个客户端**<br>本地文件自动收发任务、自动拉起独立会话做交叉代码审查、每 5 秒刷新 `Pulse` 进度面板 | macOS、Python 3.11+、Node.js 22 及本地已登录客户端（接入前须先备份用户配置） | 先用 Python 标准库 10 秒离线跑通一次双路审查与漏答拦截流程：<br>`git clone --depth 1 https://github.com/MagicKidd/agentic-coding-workflow.git && python3 -B -m unittest discover -v -s agentic-coding-workflow/projects/multi-agent-handoff/relay -p "test_review.py"`<br>完整接入见 [`projects/multi-agent-handoff/README.md`](projects/multi-agent-handoff/README.md) |

[![同一个会话自己审代码 vs 写码与审查拆到独立会话的流程对比](docs/assets/hero-workflow-demo.gif)](docs/assets/hero-workflow-demo.mp4)

<p align="center">
  <a href="docs/assets/hero-workflow-demo.mp4">1600×900 视频</a> · <a href="projects/multi-agent-handoff/rules/README.md">四模型规则加载说明</a> · <a href="projects/multi-agent-handoff/relay/skill/review.md">跨会话审查命令说明</a> · <a href="projects/multi-agent-handoff/relay/test_review.py">离线流程测试源码</a>
</p>

---

## 一、四套模型专属工程规则（单工具可直接用）

四个主流模型在推理成本、长链路写码深度、重构侵略性以及遇到未知信息时的猜测倾向上差异很大。给所有工具贴同一句“请写出高质量代码”几乎不起作用——更有效的做法是**按每个模型的特点分配任务，并用具体条款限制它最容易出错的动作**。

[`projects/multi-agent-handoff/rules/`](projects/multi-agent-handoff/rules/README.md) 提供了四套由本机真实配置脱敏整理的个人工程原则与项目启动规则：

![四个编程客户端的职责定位与核心工程约束](docs/assets/four-agent-rules.svg)

| 客户端与模型 | 适合干什么活 | 该模型专属规则重点管住了哪些动作 | 规则文件（点击直接阅读） |
| --- | --- | --- | --- |
| **Codex**<br>OpenAI 模型 | 复杂方案落地、主线代码编写与缺陷修复 | • **只在信任边界做校验，不拆碎函数**：外部输入在信任边界校验，内部直接依赖类型与既有不变量，不乱加极低概率防御检查和无意义异常捕获；单处使用的内聚逻辑留在原函数。<br>• **审代码专抓“走捷径修绿测试”**：沿真实调用链核查测试断言是否被删弱、实现是否只针对特定测试样例走捷径、异常是否被跳过或吞掉、是否夹带未说明的默认值变更。<br>• **定稿前强制两项自检**：① 工程控制论（单组件偶发报错会不会让系统失去自恢复而永久停摆、是否把重型验证塞进了非瓶颈环节）；② 第一性原理（防御对象是生产路径真风险，还是测试夹具假象）。 | [个人工程原则 `AGENTS.md`](projects/multi-agent-handoff/rules/personal/codex/AGENTS.md)<br>[项目启动规则](projects/multi-agent-handoff/rules/codex/AGENTS.md) |
| **Claude Code**<br>Claude Opus | 关键架构把关、核心设计与独立对抗复审 | • **主会话直办，不碰健康无关代码**：默认在主会话直接完成工作，仅在确需并行只读调研或严格隔离上下文时才开子智能体；禁止顺手重构无关且健康的代码，邻近改进用一句话交由用户决定。<br>• **改前先读调用方，错前提提前顶回**：改变行为前必先读目标文件、直接调用方与隐藏不变量；发现前提站不住、设计过重或接口无法成立时，直接提异议并给更简方案（协作中承接反向审核时先独立核实可达反例与现有保护）。<br>• **严格的凭据、外发与原始输出核验**：禁止迁移旧代理/密钥/钩子或启用明文凭据存储；外发前必报接收方、范围与费用并获确认；最终验证必须核对未经压缩的原始输出，禁止模拟工具成功。 | [个人工程原则 `CLAUDE.md`](projects/multi-agent-handoff/rules/personal/claude/CLAUDE.md)<br>[项目启动规则](projects/multi-agent-handoff/rules/claude/CLAUDE.md) |
| **Gemini**<br>Antigravity | 项目全局统筹、跨层疑难排障与进度溯源 | • **跨层排查隐性默认项并核实调用链**：排障时主动排查架构边界、“未填写但默认启用”的配置、看似空配置的静默代理/中间件/钩子及争抢端口与锁的进程，确认它真在当前活动调用链上再归因。<br>• **本机能查清的事实绝不反问用户**：发回复前过滤所有问句，代码、配置、锁文件、构建清单、Git 历史与日志能低成本核实的先自查，只把取舍与审批留给用户；同时不为消问号翻阅项目外受限数据。<br>• **统筹拆单与真实运行溯源**：担任统筹时按交付与验收边界拆解读写范围和回执要求；多线看板去掉内部阶段码噪音，逐任务标注经原始运行日志核实的 `调用方式 · 模型 · 思考强度`。 | [个人工程原则 `engineering-habits.md`](projects/multi-agent-handoff/rules/personal/gemini/engineering-habits.md)<br>[项目启动规则](projects/multi-agent-handoff/rules/gemini/engineering.md) |
| **DeepSeek Harness**<br>DeepSeek 模型 | 指定范围内的规则核对、交接审计与查漏（结果经 Codex 复核） | • **结论强制标四级证据，拿不准就留白**：关键判断前先标明证据类型（`实测 / 收据 / 自述 / 推断`）及独立性限制（谁实现的、看过谁的报告、是否盲审）；缺关键证据直写“未验收”与恢复条件，不靠猜测填空白。<br>• **没问题就直说没问题**：审稿时应查漏洞逐项查清，但未发现问题时直接说明没问题，额外建议单列“非阻塞”不混进结论，不为显得认真硬挑毛病。<br>• **受控接棒与严格目录围栏**：仅在负责人明确指定后承接任务；绝不为清空问号去翻阅当前任务目录之外的其他项目或受限数据。 | [个人工程原则 `AGENTS.md`](projects/multi-agent-handoff/rules/personal/deepseek/AGENTS.md)<br>[项目启动规则](projects/multi-agent-handoff/rules/deepseek/AGENTS.md) |

如果你只用上面某一个客户端，可以直接把它的个人工程原则下载到项目根目录（各文件保留了脱敏导出的 `<skills_dir>` 占位符、示例模型代号及团队内部英语回复偏好，接入自有项目时按需删改末尾环境相关条目即可）：
```sh
# 例：下载 Codex 的 AGENTS.md 或 Claude Code 的 CLAUDE.md 到当前仓库
curl -fsSL https://raw.githubusercontent.com/MagicKidd/agentic-coding-workflow/master/projects/multi-agent-handoff/rules/personal/codex/AGENTS.md -o AGENTS.md
curl -fsSL https://raw.githubusercontent.com/MagicKidd/agentic-coding-workflow/master/projects/multi-agent-handoff/rules/personal/claude/CLAUDE.md -o CLAUDE.md
```

在此之上，规则体系分两层共享通用约束：
- **四份个人规则内置的通用工程底座（各文件第 1–2 节共用）**：从第一性原理重建问题；允许放弃 `1–2%` 的局部理论优势换取更简单的代码与抗波动余量，组件达标即停；删改既有锁或默认配置前先查清保护对象并做好备份；依赖监控或 `P99` 做决定前先核对统计范围、单位、采样时间窗与重复计数；正式文档只把核实事实写为定论（建议标“提案”，缺负责人或阈值标“待定”）并与日常对话分轨。
- **多客户端联动的研发协作共同规则（[`team.md`](projects/multi-agent-handoff/rules/team.md)）**：同一任务**开发与测试强制使用不同会话 ID**（开发窗只负责写码自查不自行放行，独立测试窗只跑用例返回原证不改实现）；跨窗口协作**严禁为省 token 用摘要代替原件**（保留用户原话、已排除方案与边界）；静态检查、真实运行、物理设备与使用者验收分别记录。

<details>
<summary>展开查看规则原文片段（检验条款实际写法）</summary>

摘自 [`rules/personal/codex/AGENTS.md`](projects/multi-agent-handoff/rules/personal/codex/AGENTS.md) §3.1–3.2：
> - 在信任边界校验外部数据，内部依赖类型和已建立的不变量。仅在新的信任边界或不变量可能失效处再次检查……单处使用的逻辑优先留在原处。拆分应能明确改善可读性、隔离或测试。
> - **审查其他贡献者的交付**。沿实际调用路径核对代码、配置、测试、报告和原始记录。检查断言是否被删弱、实现是否只对特定样例走捷径、失败是否被跳过或吞掉。
> - **定稿和交付前完成两项自检**：
>   1. **工程控制论**。单个组件偶发失败会不会让整个系统永久停摆？检查过严的单向保护是否会让系统失去自恢复能力……是否把重型验证加在并非瓶颈的环节。
>   2. **第一性原理**。从用户能察觉的结果追溯到实际机制。区分生产路径上的风险、测试夹具造成的假象、极小概率的组合条件和已改变的前提。

摘自 [`rules/personal/deepseek/AGENTS.md`](projects/multi-agent-handoff/rules/personal/deepseek/AGENTS.md) §2.4：
> - 下结论前，先给关键判断标证据类型：实测 / 收据 / 自述 / 推断。缺关键类型就写「未验收」并给出恢复条件，不拿低一级的证据顶。
> - 下结论前，先写独立性限制：谁实现的、看过谁的报告、是不是盲审。
> - 主目标达成即停；额外建议单列「非阻塞」，不写进结论。

</details>

---

## 二、写码与审查彻底分窗（抓出同会话盲区）

给单个模型立好规矩后，还需要解决**“写代码的会话审不出自己漏想的场景”**。

举一个很直观的例子——业务需求只有一句话：**“顾客叫到号以后，有十分钟来取餐。”**
- `12:00`：顾客第一次被叫到号，系统按 `customer_id` 设了一个 `12:10` 到期的计时器；随后顾客临时退出了队伍。
- `12:02`：同一个顾客重新排队并再次被叫到号，这次新的取餐资格应该保留到 `12:12`。
- `12:10`：第二次叫号才过去 **8 分钟**，但 `12:00` 留下的旧计时器到期触发了——因为只核对了顾客编号、没核对“本次叫号编号（`call_id`）”，旧回调直接把有效的新预约提前取消了。

如果让写出这段代码的同一个会话去自查，它默认“一个顾客同一时刻只有一次叫号”，十有八九觉得逻辑没问题；人工复制代码去问另一个窗口时，只要顺手把前一个模型的思路说明粘了过去，第二个窗口也很容易顺着同一假设滑过去。

本仓库的复核工具（[`relay/skill/review.md`](projects/multi-agent-handoff/relay/skill/review.md)）用**物理隔离会话**解决这个问题：

![四套客户端启动规则、双会话隔离审查与本机文件总线结构图](docs/assets/architecture-overview.svg)

1. **写码会话交出固定版本后停手**：主写窗口冻结当前候选版本；统筹窗口保留用户最初的原话与边界条件，在首轮评审前剥离作者自评、历史答案和统筹猜测。
2. **自动派给两个全新的只读会话分别审查**：
   - **两阶段黑箱回归会话（`blackbox`）**：先逐项核查 12 道通用可观察检查项（完整题库见 [`review_cases.json`](projects/multi-agent-handoff/relay/review_cases.json)，涵盖范围遗漏、最终用户可见步、相邻边界保护、重试恢复条件、产品缺陷与仿真误差区分等）；只有把这 12 项全部答完交卷，队列才会解锁该项目以前踩过的历史回归旧题发给它继续查（避免一开始就盯着旧错看而收窄视野）。
   - **无题库对抗挑刺会话（`reverse`）**：只给原始需求、边界和冻结代码，不给任何题库、也不给作者解释，专门沿真实调用链找“什么可达场景下现有保护会失效”。
3. **漏答自动拦截与独立复测**：只要有必查项漏答（哪怕其他回答里顺嘴提到了该题编号），队列也会自动卡住不放行（见 [`test_review.py`](projects/multi-agent-handoff/relay/test_review.py)）；修好代码后，必须由独立测试会话同时验证“旧计时器不误杀新预约”与“单次预约满十分钟正常到期”才算闭环。

---

## 三、Mac 多客户端自动派单与 Pulse 进度面板

如果你在同一台 Mac 上同时打开 Codex 桌面端、Claude Code 终端、Antigravity（Gemini）和 DeepSeek Harness 干活，`projects/multi-agent-handoff` 负责**替你省掉在几个窗口之间来回复制粘贴的机械操作**：

- **本地文件自动投递与唤醒**：统筹窗口发出任务后，请求原文、SHA-256 已读回执、审查报告和最终裁定全部保存为本机普通文件，并通过本地适配器自动唤醒对应的目标会话去读原件、干活、回信。
- **区分“打开看过”和“真正验过”**：可选的 `Pulse` 侧边栏面板每 5 秒读取一次本地文件状态，清楚标出每个窗口当前是**已派发、已读、已交齐报告、已拍板，还是已完成独立复测**，哪个窗口卡住没交卷一眼就能看到。

[![Pulse 面板实时追踪本地派单、已读回执与独立审查状态](docs/assets/multi-agent-pulse-demo.gif)](docs/assets/multi-agent-pulse-demo.mp4)

<p align="center">
  <a href="docs/assets/multi-agent-pulse-demo.mp4">1600×900 视频</a> · <a href="projects/multi-agent-handoff/README.md">macOS 本机安装与临时目录试跑步骤</a> · <a href="projects/multi-agent-handoff/pulse/README.md">Pulse 面板构建与配置</a>
</p>

### 仓库里具体有什么文件

```text
.
├── skills/multi-agent-handoff/SKILL.md          # 可独立安装的跨会话交接与 12 项黑箱+对抗审查技能
├── projects/multi-agent-handoff/
│   ├── rules/
│   │   ├── team.md / team_en.md                 # 多客户端联动共同规则（开发测试分窗、禁摘要失真）
│   │   ├── personal/{codex,claude,gemini,deepseek}/  # 四个客户端各自可独立复用的个人工程规则
│   │   └── {codex,claude,gemini,deepseek}/      # 四个客户端接入协作时的项目启动规则
│   ├── relay/
│   │   ├── relay.py / handoff_queue.py / review_stage.py / install_local.py  # 文件总线、双路审查状态机与 macOS 安装脚本
│   │   ├── review_cases.json / review_cases_en.json  # 12 项通用黑箱可观察检查题库（中/英）
│   │   └── test_*.py / test_deepseek_desktop.mjs     # 68 项 Python 标准库单测 + 3 项 Node 客户端适配测试
│   └── pulse/                                   # 每 5 秒轮询本机协作状态的 Pulse 面板源码
└── scripts/media/render.mjs                     # 仓库内演示视频、GIF 与 SVG 图表的代码渲染脚本
```

---

## 适用范围与已知限制

- **规则跨平台，自动总线仅限 macOS**：`rules/` 与 `skills/` 下的所有规则文档均为纯 Markdown，任何操作系统和项目都能直接拷走使用；`relay/install_local.py` 中的自动唤醒窗口与后台守护进程依赖 **macOS**（`launchd`、本地 Unix Socket 及各客户端在 Mac 上的本地会话目录）。
- **离线测试只验流程，不测模型智商**：运行下方 71 项离线测试只写系统临时目录，用合成夹具验证文件锁、消息投递、已读回执和“漏答不放行”的状态机逻辑，无需联网或配置 API 密钥，也**不代表对大模型推理质量的评测**：
  ```sh
  python3 -B -m unittest discover -s projects/multi-agent-handoff/relay
  node --test projects/multi-agent-handoff/relay/test_deepseek_desktop.mjs
  ```
- **接入真实客户端前请先备份配置**：执行 `install_local.py` 连接本机真实客户端时，脚本会向 `~/.codex`、`~/.claude`、`~/.gemini`、`~/.dsh` 与 `~/Library/LaunchAgents` 写入启动规则块、钩子和三个后台 worker。动手前请先备份上述目录并在测试账户试跑；模型登录态与额度仍由各客户端自行管理。
- **开源许可**：采用 [MIT 许可证](LICENSE) 发布。
