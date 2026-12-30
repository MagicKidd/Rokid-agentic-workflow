<div align="center">

![Quartet — 四份按模型性格量身打磨的工程规则，与写码、盲审物理分窗的本机工作流](docs/assets/hero-banner-zh.png)

<p align="center">
  <a href="#一因材施教四份按模型特点打磨的工程规则"><img src="https://img.shields.io/badge/rules-Codex_·_Claude_·_Gemini_·_DeepSeek-121726?style=flat-square" alt="Models"></a>
  <a href="#二异席盲审写代码的会话不批改自己的作业"><img src="https://img.shields.io/badge/review-12_黑箱判据_+_无题库反审-13261E?style=flat-square" alt="Blind Review"></a>
  <a href="#三原生协同留在官方客户端本机自动交接"><img src="https://img.shields.io/badge/macOS-原生客户端本机总线-152234?style=flat-square" alt="macOS Bus"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-1E2638?style=flat-square" alt="License"></a>
</p>

<p>
  <a href="README.md">English</a> · <b>简体中文</b> · <a href="#一因材施教四份按模型特点打磨的工程规则">四模型规则</a> · <a href="#二异席盲审写代码的会话不批改自己的作业">异席盲审</a> · <a href="#三原生协同留在官方客户端本机自动交接">本机协同</a> · <a href="#四快速取用与适用边界">快速取用</a>
</p>

<p>
  不拿同一句空泛提示词对付所有 AI，也不让写出漏洞的会话批改自己的代码。<br>
  单开任一工具可直接复用它的专属工程规则；在 Mac 上可将四个官方客户端连成自动交接的协同团队。
</p>

</div>

---

## 一、因材施教：四份按模型特点打磨的工程规则

四个主流模型在长链路实现、架构直觉、跨层检索与未知留白上的脾气截然不同。我们把日常重度工程里踩出的经验，打磨成四份**顺应各自长板、卡住各自通病**的独立规则文件（纯 Markdown，单开任一工具即可直接生效）：

![四个编程客户端的禀赋定位与专属工程约束](docs/assets/four-agent-rules-zh.png)

| 客户端 | 团队角色 | 专属规则重点卡住的高频失误 | 规则源文件 |
| :--- | :--- | :--- | :--- |
| **Codex** | 主线架构与长链路实现 | 仅在信任边界校验 · 单处逻辑不拆碎函数 · 审码抓删弱断言 · 交付前双自检 | [`AGENTS.md`](projects/multi-agent-handoff/rules/personal/codex/AGENTS.md) · [协作启动版](projects/multi-agent-handoff/rules/codex/AGENTS.md) |
| **Claude Code** | 关键架构把关与挑刺 | 主会话直办禁顺手重构 · 动笔前读直接调用方 · 错前提提前顶回 · 核对原始输出 | [`CLAUDE.md`](projects/multi-agent-handoff/rules/personal/claude/CLAUDE.md) · [协作启动版](projects/multi-agent-handoff/rules/claude/CLAUDE.md) |
| **Gemini** | 全局统筹与跨层排障 | 查未填默认开启项与静默中间层 · 本机能查绝不反问 · 日志级模型与强度溯源 | [`engineering-habits.md`](projects/multi-agent-handoff/rules/personal/gemini/engineering-habits.md) · [协作启动版](projects/multi-agent-handoff/rules/gemini/engineering.md) |
| **DeepSeek** | 清单核查与证据审计 | 结论强制标四级证据（实测/收据/自述/推断） · 缺证留白 · 没问题不硬挑假毛病 | [`AGENTS.md`](projects/multi-agent-handoff/rules/personal/deepseek/AGENTS.md) · [协作启动版](projects/multi-agent-handoff/rules/deepseek/AGENTS.md) |

在四份专属规则之下，共用两层基础契约：
- **通用工程底座（各个人规则第 1–2 节）**：第一性原理重建问题；允许用 `1–2%` 局部理论优势换代码简化与负载余量；改旧锁与默认配置前先溯源备份；看监控或 `P99` 前对齐采样口径；正式文档标“提案/待定”并与对话分轨。
- **多端协作契约（[`team.md`](projects/multi-agent-handoff/rules/team.md)）**：同一任务**开发与测试强制使用不同会话 ID**（写码窗不自测放行，测试窗不改实现）；跨窗交接禁为省 token 用摘要代替原件；静态、离线、真服务、真机与真人体验分层记账。

<details>
<summary>展开查看规则原文摘录与脱敏裁剪说明</summary>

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

*注：`personal/` 个人规则末尾保留了可选本地工具引用（如 `planning-with-files`、`RTK`、`<skills_dir>` 看板模板与示例模型代号），协作启动规则末尾保留了团队英语回复约定；复用到自有项目时按需删减末尾段落即可。*

</details>

---

## 二、异席盲审：写代码的会话，不批改自己的作业

单模型规则能管住编码动作，却消不掉**同上下文盲区**——写代码的会话在自查时，只会验证“代码符不符合我刚才的设想”；手工复制代码去问另一窗口时，顺手粘上的修改说明也会把审稿方带进同一假设。

[![同会话自写自审放过状态重入漏洞 vs 加载专属规则并拆分独立盲审会话](docs/assets/hero-workflow-demo-zh.gif)](docs/assets/hero-workflow-demo-zh.mp4)

<p align="center">
  <a href="docs/assets/hero-workflow-demo-zh.mp4">观看 1600×880 高清原片</a> · <a href="projects/multi-agent-handoff/relay/review_cases.json">12 项通用黑箱检查题库</a> · <a href="projects/multi-agent-handoff/relay/skill/review.md">阶段复核命令说明</a>
</p>

以“顾客叫到号后有十分钟取餐”为例：`12:00` 首次叫号退出、`12:02` 重新排队再叫号，若到期回调只认 `customer_id` 而不核对本次 `call_id`，`12:10` 旧计时器就会把刚过 8 分钟的有效新预约提前取消。`Quartet` 通过物理拆窗拦截此类盲区：

![四套模型规则、双独立只读盲审室与本机文件总线结构图](docs/assets/architecture-zh.png)

- **冻结版本，剥离自辩**：开发窗停写交出固定版本；统筹保留用户原话与边界，首轮盲审前剥离作者自评、历史答案与统筹猜测。
- **两阶段黑箱（`02A`）+ 无题库反审（`02B`）**：黑箱窗必须先答完 [**12 道通用可观察判据**](projects/multi-agent-handoff/relay/review_cases.json)（范围遗漏、最终用户可见步、重试恢复、产品缺陷与仿真时钟误差剥离等）才解锁模块历史旧题；反审窗零题库直追真实调用链上的可达反例。
- **漏答硬拦截与独立复测**：任一必查项未正式作答（哪怕其他回答顺带提到了该题号），队列仍保持锁定（见 [`test_review.py`](projects/multi-agent-handoff/relay/test_review.py)），修复后由独立测试窗验证双路径闭环。

---

## 三、原生协同：留在官方客户端，本机自动交接

在同一台 Mac 上并行使用 Codex 桌面端、Claude Code CLI、Antigravity 与 DeepSeek Harness 时，无需把代码迁入第三方套壳界面，**直接复用各官方客户端已有登录态与包月订阅**，免去人肉切窗口复制粘贴：

[![Pulse 状态面板实时追踪本机派单、已读回执与异席盲审进度](docs/assets/multi-agent-pulse-demo-zh.gif)](docs/assets/multi-agent-pulse-demo-zh.mp4)

<p align="center">
  <a href="docs/assets/multi-agent-pulse-demo-zh.mp4">观看 1600×860 高清原片</a> · <a href="projects/multi-agent-handoff/README.md">macOS 本机接入指南</a> · <a href="projects/multi-agent-handoff/pulse/README.md">Pulse 面板配置</a>
</p>

- **原地自动唤醒**：各窗口首次执行 `agent-handoff bind` 认领身份后，统筹窗调用 `send` 或 `review launch` 派单，本地适配器即自动唤醒目标会话原地 `read` 与 `reply`。
- **已读不等于验收通过**：本地文件总线与复核状态机严格区分**已投递 → SHA-256 已读 → 报告收齐 → 统筹裁定 → 独立复测**；可选的 `Pulse` 侧栏每 5 秒轮询阶段进度、最新消息摘要与工作树回执。

---

## 四、快速取用与适用边界

按你手头的环境，挑最轻的一层直接开始：

**1. 单独下载某一份模型工程规则（跨平台 · 零安装）**
```sh
RAW="https://raw.githubusercontent.com/MagicKidd/quartet/master/projects/multi-agent-handoff/rules/personal"
curl -fsSL "$RAW/codex/AGENTS.md" -o AGENTS.md      # Codex 个人工程原则
curl -fsSL "$RAW/claude/CLAUDE.md" -o CLAUDE.md     # Claude Code 个人工程原则
```

**2. 安装自包含的异席双路盲审技能（跨平台 · 内附 12 项通用黑箱判据）**
```sh
npx skills add MagicKidd/quartet
```
> 不装 macOS 后台总线时，手动新开两个干净只读会话，分别对冻结改动执行 [`SKILL.md`](skills/multi-agent-handoff/SKILL.md) 中的 `Pass A` 与 `Pass B` 即可。

**3. 离线自检门禁状态机与接入 macOS 本机总线**
```sh
git clone --depth 1 https://github.com/MagicKidd/quartet.git
python3 -B -m unittest discover -v -s quartet/projects/multi-agent-handoff/relay -p "test_review.py"
```
> 完整本机接入步骤见 [`projects/multi-agent-handoff/README.md`](projects/multi-agent-handoff/README.md)。

<details>
<summary>查看仓库目录结构与全量 71 项离线测试命令</summary>

```text
.
├── skills/multi-agent-handoff/SKILL.md          # 自包含异席双路盲审技能（含 12 项黑箱判据）
├── projects/multi-agent-handoff/
│   ├── rules/
│   │   ├── team.md / team_en.md                 # 多端协作契约（开发测试分窗、禁摘要失真）
│   │   ├── personal/{codex,claude,gemini,deepseek}/  # 四客户端独立个人工程规则（中/英）
│   │   └── {codex,claude,gemini,deepseek}/      # 四客户端多会话协作启动规则（中/英）
│   ├── relay/
│   │   ├── relay.py / handoff_queue.py / review_stage.py / install_local.py
│   │   ├── review_cases.json / review_cases_en.json  # 12 项通用可观察黑箱题库（中/英）
│   │   └── test_*.py / test_deepseek_desktop.mjs     # 68 项 Python 单测 + 3 项 Node 适配测试
│   └── pulse/                                   # 5 秒轮询的 Pulse 状态面板源码
└── scripts/media/render.mjs                     # Chromium @2x + FFmpeg 双语视觉渲染脚本
```

运行全量离线测试（Python 3.11+ 标准库与 Node.js 22，仅写系统临时目录）：
```sh
python3 -B -m unittest discover -s projects/multi-agent-handoff/relay
node --test projects/multi-agent-handoff/relay/test_deepseek_desktop.mjs
```

</details>

### 适用边界与已知限制

- **纯文本规则跨平台，自动唤醒仅限 macOS**：`rules/` 与 `skills/` 适用于任意操作系统；`install_local.py` 的原生会话唤醒依赖 macOS（`launchd`、本地 Unix Socket 与客户端本地会话目录）。
- **离线单测只验状态机，不测模型推理能力**：71 项离线测试使用合成夹具验证文件锁、回执与“漏答不放行”门禁逻辑，无需联网或 API 密钥，不代表对大模型智商的评测。
- **实装前请备份用户配置**：运行 `install_local.py` 会写入 `~/.local`、`~/.codex`、`~/.claude`、`~/.gemini`（含 Antigravity sidecar 与命令白名单）、`~/.dsh` 及 `~/Library/LaunchAgents`，请先备份并在测试账户验证。采用 [MIT License](LICENSE) 开源。
