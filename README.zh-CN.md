<p align="center">
  <a href="README.md">English</a> · <b>简体中文</b> · <a href="#按你的使用场景快速接入">快速接入</a> · <a href="#一四套模型专属工程规则管住单模型编码质量">四模型工程规则</a> · <a href="#二写码与审查物理分窗抓出单窗口看不见的漏洞">跨会话盲审机制</a> · <a href="#三本机多模型自动协同与-pulse-状态面板">本机多端协同</a> · <a href="#适用范围与已知限制">限制说明</a>
</p>

# Agentic Coding Workflow

**用模型专属工程规则与跨会话双路盲审，把复杂代码库里的 AI 改动管到可上线水准。**

单靠默认提示词和单个聊天窗口推进真实工程，很容易陷入“写得快、救火慢”的循环：模型没搞清既有保护逻辑就动手删改、到处乱堆防御判空和碎函数、把测试断言改弱来凑单测绿灯，而且同一个上下文自己审代码查不出自己的思维盲区。这个仓库提供三层**可按需单独取用**的工程配置与本地工具：

- **约束单模型的编码与排障习惯** —— 针对 **Codex、Claude Code、Gemini、DeepSeek** 各自长板与高频失误定制的工程规则文件（纯 Markdown，只用其中任一工具也能直接放进项目生效）。
- **把“写代码”与“审代码”物理拆到独立会话** —— 将实现会话与“12 项通用黑箱检查 + 无题库对抗挑刺”彻底隔离，拦住同窗口自审放过的隐蔽边界。
- **在 Mac 上把四个主流模型组合成一支协同团队** —— 各模型留在官方原生客户端里（直接复用现有登录态与包月订阅，无需额外接中转 API），由本地文件总线自动派单并严格区分“已读”与“验收通过”，配合 `Pulse` 面板每 5 秒同步项目与消息状态。

[![同会话自写自审放过状态重入漏洞 vs 加载工程规则并拆分独立审查会话](docs/assets/hero-workflow-demo.gif)](docs/assets/hero-workflow-demo.mp4)

<p align="center">
  <a href="docs/assets/hero-workflow-demo.mp4">观看 1600×900 高清视频</a> · <a href="projects/multi-agent-handoff/rules/README.md">四模型规则目录</a> · <a href="projects/multi-agent-handoff/relay/review_cases.json">12 项通用黑箱检查题库</a> · <a href="projects/multi-agent-handoff/README.md">macOS 本机接入指南</a>
</p>

---

## 按你的使用场景快速接入

不需要一次性部署整套工具。根据你当前遇到的实际卡点，挑最轻的一层直接拿走：

**1. 你主要用某一个 AI 编程工具，想让它少乱改代码、少堆废逻辑、如实汇报验证缺口（跨平台 · 零安装）**
直接把对应模型的个人工程原则拷进项目目录（各文件第 1–3.1 节通用工程条款开箱即用，末尾本地可选工具段落可按自有环境删减；四端对比见[下一节](#一四套模型专属工程规则管住单模型编码质量)）：
```sh
# 任选你在用的客户端下载到项目根目录（纯文本，无任何运行时依赖）
curl -fsSL https://raw.githubusercontent.com/MagicKidd/agentic-coding-workflow/master/projects/multi-agent-handoff/rules/personal/codex/AGENTS.md -o AGENTS.md
curl -fsSL https://raw.githubusercontent.com/MagicKidd/agentic-coding-workflow/master/projects/multi-agent-handoff/rules/personal/claude/CLAUDE.md -o CLAUDE.md
```

**2. 你想在现有客户端或团队规范里引入“开发与盲审分窗”验收门禁（跨平台 · 1 行命令）**
安装自包含的 [`skills/multi-agent-handoff/SKILL.md`](skills/multi-agent-handoff/SKILL.md)（内附完整的 12 项通用黑箱检查判据与无题库对抗挑刺流程；不装后台总线时，手动新开两个只读会话分别对冻结改动执行该技能的 `Pass A` 与 `Pass B` 即可）：
```sh
npx skills add MagicKidd/agentic-coding-workflow
```

**3. 你在 Mac 上同时用多个模型啃复杂项目，想省掉人肉切窗口复制粘贴并防止传话污染（macOS 本机联动）**
接入前可以先用 Python 3.11+ 标准库在临时目录跑通一次双路派单与“漏答自动拦截”流程（无需填 API 密钥，不改本机任何配置）：
```sh
git clone --depth 1 https://github.com/MagicKidd/agentic-coding-workflow.git
python3 -B -m unittest discover -v -s agentic-coding-workflow/projects/multi-agent-handoff/relay -p "test_review.py"
```
验证通过后，按 [`projects/multi-agent-handoff/README.md`](projects/multi-agent-handoff/README.md) 连接本机原生客户端。

---

## 一、四套模型专属工程规则：管住单模型编码质量

网上大多数通用规则之所以失灵，是因为只喊“请写出整洁可维护的代码”，却没有针对不同模型的真实行为惯性下药：有的模型擅长啃长链路实现但爱堆过度防御和碎函数，有的模型架构直觉极敏锐但顺手重构会快速烧光高价额度，有的模型遇到缺证据时习惯靠猜填空白。

[`projects/multi-agent-handoff/rules/`](projects/multi-agent-handoff/rules/README.md) 开源了四套从真实工程配置脱敏导出的规则，**让每个模型干最擅长的活，并用硬条款卡住它最容易犯的错**：

![四个编程客户端的职责分工与核心工程约束概览](docs/assets/four-agent-rules.svg)

| 客户端与模型 | 赋予你的能力（团队分工） | 规则文件具体管住了哪些高频失误 | 直接阅读 / 复用 |
| --- | --- | --- | --- |
| **Codex**<br>OpenAI 模型 | **主力架构落地与重装编码**<br>稳健推进复杂设计与长链路主线实现 | • **禁止乱堆防御代码与碎函数**：外部数据只在信任边界校验，内部直接依赖类型与已建立的不变量；单处调用的内聚逻辑留在原函数，不为形式感拆碎。<br>• **审代码专抓“作弊式修绿单测”**：沿真实调用链核查测试断言是否被删弱、实现是否只针对测试样例走捷径、失败异常是否被静默吞掉。<br>• **交活前强制过两道自检**：① **工程控制论**（单组件偶发报错会不会让系统失去自恢复而永久卡死；是否把重型校验塞进了非瓶颈路径）；② **第一性原理**（防的是生产路径真风险，还是测试夹具假象）。 | [个人工程原则 `AGENTS.md`](projects/multi-agent-handoff/rules/personal/codex/AGENTS.md)<br>[项目启动规则](projects/multi-agent-handoff/rules/codex/AGENTS.md) |
| **Claude Code**<br>Claude Opus | **关键架构把关与独立挑刺**<br>把高价推理额度集中用在设计拐点与对抗复审上 | • **主会话直办，不碰健康无关代码**：默认在主会话直接解决问题，仅在确需并行只读调研或隔离上下文时才开子智能体；禁止顺手重构无关健康代码，邻近优化一句话交给用户定夺。<br>• **改前必读调用方，错前提提前顶回**：动代码前先读直接调用方与隐藏不变量；发现需求前提站不住、设计过重或接口无法自洽时，动笔前直接提异议并给更简方案。<br>• **严格的凭据、外发与原始输出核验**：禁止迁移旧密钥/钩子或启用明文凭据存储；外发前必报接收方与费用并获确认；最终验证必须核对未经压缩的原始输出，禁止模拟工具成功。 | [个人工程原则 `CLAUDE.md`](projects/multi-agent-handoff/rules/personal/claude/CLAUDE.md)<br>[项目启动规则](projects/multi-agent-handoff/rules/claude/CLAUDE.md) |
| **Gemini**<br>Antigravity | **全局统筹与跨层疑难排障**<br>跨层定位隐蔽故障，把控多线交付与运行溯源 | • **跨层查隐性默认配置并核实调用链**：排障主动检查架构边界、“未填写但默认启用”的配置项、看似空配置的静默代理/中间件/钩子及争抢端口与锁的进程，确认真在当前活动调用链上再归因。<br>• **本机能查清的事实绝不反问用户**：回复前逐句过滤问号，能从代码、配置、锁文件、构建清单、Git 历史与日志低成本查清的先自查，只把真取舍与权限审批留给用户（同时严禁翻阅项目外受限数据）。<br>• **按验收边界拆单与真实运行溯源**：统筹拆解读写范围与回执要求；多线状态看板去掉内部阶段码噪音，逐任务标注经原始运行日志核实的 `调用方式 · 模型 · 思考强度`。 | [个人工程原则 `engineering-habits.md`](projects/multi-agent-handoff/rules/personal/gemini/engineering-habits.md)<br>[项目启动规则](projects/multi-agent-handoff/rules/gemini/engineering.md) |
| **DeepSeek Harness**<br>DeepSeek 模型 | **诚实核查与交接漏洞审计**<br>低成本、高细致度地完成指定范围查漏（经 Codex 复核） | • **结论强制标四级证据，不知道就留白**：下判断前先标明证据类型（`实测 / 收据 / 自述 / 推断`）与独立性限制（谁写的、看过谁的报告、是否盲审）；缺关键证据直写“未验收”与补验条件，绝不靠猜填空白。<br>• **如实报告干净状态，不硬挑假毛病**：应查漏洞逐项查清，但没发现缺陷就直说没问题，额外建议单列“非阻塞”不混进结论。<br>• **受控接棒与严格目录围栏**：仅在负责人明确指定后接手任务；绝不为清空问号去翻阅当前任务目录之外的其他项目或受限数据。 | [个人工程原则 `AGENTS.md`](projects/multi-agent-handoff/rules/personal/deepseek/AGENTS.md)<br>[项目启动规则](projects/multi-agent-handoff/rules/deepseek/AGENTS.md) |

> 说明：各文件由本机实际配置脱敏导出——`personal/` 个人规则末尾保留了可选本地工具与模板引用（如 `planning-with-files`、`RTK`、`<skills_dir>` 看板模板与示例模型代号），多端项目启动规则（`rules/{codex,claude,gemini,deepseek}/` 与 `team.md`）末尾保留了团队内部英语回复约定；复用到自有项目时按需删改末尾环境相关段落即可。

在各自专属条款之下，整套规则共享两层工程底座：
1. **四份个人规则内置的通用工程纪律（各文件第 1–2 节）**：细节纠缠时先退一步从第一性原理重建问题；允许放弃 `1–2%` 的局部理论优势换取更简单的代码与负载余量，组件达标即停；删改既有锁或默认配置前先查清保护对象并备份；看监控或 `P99` 前先核对统计范围、单位、采样时间窗与共享资源重复计数；正式交付文档只把核实事实写为定论（建议标“提案”，缺项标“待定”）并与日常对话分轨。
2. **多模型联动的研发协作共同规则（[`team.md`](projects/multi-agent-handoff/rules/team.md)）**：同一任务**开发与测试强制分属不同会话 ID**（写码会话无权自行测试放行，独立测试会话只跑用例返回原证、不改实现代码）；跨窗口协作**严禁为省 token 用摘要代替原件**（完整传递用户原话、已排除方案与约束边界）；静态检查、离线夹具、真服务、物理真机与真人体验分层记账，绝不拿单测绿灯冒充实境通过。

<details>
<summary>展开查看规则原文片段（直看真实条款密度）</summary>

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

## 二、写码与审查物理分窗：抓出单窗口看不见的漏洞

单个模型的规则再严密，也跨不过**“同上下文锚定”**：写代码的会话在写下第一行逻辑时就已经默认了一套前提，让它在同一个窗口里自查，它只会验证“我的代码符不符合我刚才的设想”；即便你手工把代码粘到第二个窗口，只要顺手带上了前一个模型的修改说明，审稿模型也很快会被带进同一套假设里。

看一个极简却典型的状态重入漏洞——需求只有一句话：**“顾客叫到号以后，有十分钟来取餐。”**
- `12:00`：顾客第一次被叫号，代码按顾客编号（`customer_id`）设了 `12:10` 到期的回调；随后顾客临时退出队列。
- `12:02`：同一顾客重新排队并再次被叫号，新取餐窗口应保留到 `12:12`。
- `12:10`：第二次叫号才过去 **8 分钟**，`12:00` 留下的旧回调准时触发——因未核对本次叫号编号（`call_id`），直接把有效的新预约提前取消了。

要稳定抓出“作者压根没往那儿想”的漏洞，[`relay/skill/review.md`](projects/multi-agent-handoff/relay/skill/review.md) 采用**冻结候选版本 + 双独立只读会话背靠背盲审**：

![四套客户端启动规则、双会话隔离审查与本机文件总线结构图](docs/assets/architecture-overview.svg)

1. **冻结版本并剥离作者自辩**：开发窗停写交出固定版本；统筹窗保留用户原话与约束边界，在首轮盲审前彻底剥离作者的自我解释、历史答案与统筹猜测。
2. **两间全新只读会话从不同视角独立首判**：
   - **02A 两阶段黑箱回归窗（`blackbox` · 防旧错复发，同时防题库收窄视野）**：先逐项答完 [**12 道通用可观察检查题（`review_cases.json`）**](projects/multi-agent-handoff/relay/review_cases.json)——覆盖**交付范围与最终用户可见步**（`scope / result / boundary`）、**组件职责与局部全局取舍**（`ownership / burden / tradeoff`）、**多入口覆盖、真实数据依赖与重试恢复**（`coverage / dependency / recovery`）、以及**无对照不归因、区分产品故障与测试/仿真时钟误差**（`attribution / measurement / cost`）。只有 12 题全部交齐，队列才向该窗口解锁当前模块匹配的历史事故旧题。
   - **02B 无题库对抗挑刺窗（`reverse` · 专挖预设盲区）**：不给任何检查清单，只拿原始需求、边界与冻结代码，沿真实调用链寻找可触发的反例并核查现有保护能否拦住。
3. **漏答硬门禁与独立复测**：只要有必查题未正式作答（哪怕其他回答正文中顺带提到了该题号），队列仍保持锁定不放行（见 [`test_review.py`](projects/multi-agent-handoff/relay/test_review.py)）；修复后须由独立测试会话同时验证“旧回调不误杀新预约”与“单次叫号满十分钟正常到期”。

---

## 三、本机多模型自动协同与 Pulse 状态面板

当你在同一台 Mac 上同时运行 Codex 桌面端、Claude Code CLI、Antigravity（Gemini）与 DeepSeek Harness 时，`projects/multi-agent-handoff` 把你从“切窗口复制粘贴的传话筒”解放出来，让你专注做目标定义与架构拍板：

- **留在各自官方原生客户端工作，直接复用现有订阅额度**：无需把代码迁入第三方套壳界面，也不用额外配置按量计费的中转 API；日常只需在各窗口执行一次 `agent-handoff bind` 认领会话身份，之后在统筹窗用 `send` 或 `review launch` 派单，本地适配器即会自动唤醒目标客户端原地 `read` 与 `reply`。
- **严格区分“打开看过”与“真正验过”**：本地文件总线与复核状态机分别记录**已投递 → SHA-256 已读回执 → 审查报告收齐 → 统筹记录裁定 → 独立复测通过**；可选的 `Pulse` 侧边栏面板每 5 秒轮询项目阶段进度、最新总线消息摘要及工作树/回执状态。

[![Pulse 面板实时轮询本机派单、已读回执与独立审查进度](docs/assets/multi-agent-pulse-demo.gif)](docs/assets/multi-agent-pulse-demo.mp4)

<p align="center">
  <a href="docs/assets/multi-agent-pulse-demo.mp4">观看 1600×900 高清视频</a> · <a href="projects/multi-agent-handoff/README.md">macOS 本机安装与隔离目录试跑</a> · <a href="projects/multi-agent-handoff/pulse/README.md">Pulse 面板构建与配置</a>
</p>

### 仓库文件结构

```text
.
├── skills/multi-agent-handoff/SKILL.md          # 自包含的跨会话交接与双路盲审技能（内附 12 项通用检查判据）
├── projects/multi-agent-handoff/
│   ├── rules/
│   │   ├── team.md / team_en.md                 # 多客户端协作共同规则（开发测试分窗、禁摘要失真）
│   │   ├── personal/{codex,claude,gemini,deepseek}/  # 四客户端可单独复用的个人工程原则（中/英）
│   │   └── {codex,claude,gemini,deepseek}/      # 四客户端多会话协作项目启动规则（中/英）
│   ├── relay/
│   │   ├── relay.py / handoff_queue.py / review_stage.py / install_local.py  # 文件总线、双路审查状态机与 macOS 安装器
│   │   ├── review_cases.json / review_cases_en.json  # 12 项通用可观察黑箱检查题库（中/英）
│   │   └── test_*.py / test_deepseek_desktop.mjs     # 68 项 Python 标准库单测 + 3 项 Node 客户端适配测试
│   └── pulse/                                   # 5 秒轮询本机协作状态的 Pulse 面板源码与构建脚本
└── scripts/media/render.mjs                     # 仓库内演示视频、GIF 与 SVG 图表的确定性渲染脚本
```

---

## 适用范围与已知限制

- **规则与技能跨平台通用，自动窗口总线仅限 macOS**：`rules/` 与 `skills/` 下全部文件均为纯 Markdown，适用于 Linux、Windows 与 macOS 的任意代码库；`relay/install_local.py` 中的原生会话唤醒与后台常驻进程依赖 **macOS**（`launchd`、本地 Unix Socket 及各客户端本地会话目录）。
- **离线测试验证的是队列与门禁状态机，而非大模型能力评测**：执行下方 71 项离线测试仅读写系统临时目录，用合成夹具核验文件锁、会话路由、已读回执与“漏答不放行”逻辑，无需联网或 API 密钥，也**不代表对真实模型推理质量的评测**：
  ```sh
  python3 -B -m unittest discover -s projects/multi-agent-handoff/relay
  node --test projects/multi-agent-handoff/relay/test_deepseek_desktop.mjs
  ```
- **接入真实客户端前请先备份用户目录**：运行 `install_local.py` 会向 `~/.local`（CLI 与运行文件）、`~/.codex`、`~/.claude`、`~/.gemini`（含 Antigravity sidecar 与命令白名单）、`~/.dsh` 与 `~/Library/LaunchAgents` 写入启动规则块、钩子与三个后台 worker。实装前请备份上述目录并在测试账户验证；模型登录态与调用额度仍由各原生客户端自行管理。
- **开源许可**：[MIT License](LICENSE)。
