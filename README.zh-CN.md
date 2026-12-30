<p align="center">
  <a href="README.md">English</a> · <b>简体中文</b> · <a href="#四模型专属规则拒绝一份通用鸡汤">四模型规则</a> · <a href="#为什么单靠好规则还不够双路隔离盲审">双盲防自审</a> · <a href="#本机四端免粘贴总线与-pulse-实时看板">本机总线与 Pulse</a> · <a href="projects/multi-agent-handoff/README.md">macOS 接入</a>
</p>

# Agentic Coding Workflow

**先用专属规则治好每个 AI 的臭毛病，再让四个模型像真工程团队一样背靠背写码与盲审。**

[![规则](https://img.shields.io/badge/专属规则-Codex_·_Claude_·_Gemini_·_DeepSeek-1B1E31?style=flat-square)](#四模型专属规则拒绝一份通用鸡汤) [![盲审](https://img.shields.io/badge/双路盲审-零剧透防同窗自嗨-183C28?style=flat-square)](#为什么单靠好规则还不够双路隔离盲审) [![看板](https://img.shields.io/badge/Pulse-本机免粘贴总线_&_5s看板-1F2E3D?style=flat-square)](#本机四端免粘贴总线与-pulse-实时看板) [![许可](https://img.shields.io/badge/license-MIT-2A3348?style=flat-square)](LICENSE)

重度用 AI 写复杂工程，90% 的返工都栽在两件事上：
1. **单模型没立硬规矩，各自带着顽疾狂奔**：遇到报错顺着错前提硬打补丁、把非瓶颈模块越改越臃肿、没查清旧锁在防什么就敢删、单测假数据一绿就敢拍胸脯报“已完美修复”。
2. **让写出 Bug 的同一个会话自审代码**：同窗自查 100% 共享刚才的思维盲区；就算你开多个窗口手工复制粘贴，只要顺手带上了前一个模型的解释，第二个模型也会瞬间被带进同一条沟里。

这套仓库把高强度实战磨出来的**四模型专属工程规则**、**零剧透双路盲审法**与**本机四端免粘贴交接总线**完整脱敏开源。**不用绑定整套系统，按你现在的工具挑一层拿走就能直接见效：**

| 你的使用场景 | 30 秒内怎么直接用起来 |
| --- | --- |
| **只用单个模型**（Codex / Claude Code / Gemini / DeepSeek） | 直接拷走下方针对该模型性格与翻车姿势定制的 **`AGENTS.md` / `CLAUDE.md` 个人工程原则**，零依赖立竿见影。 |
| **想治“同窗自审漏 Bug”**（保留现有编辑器与工作流） | 终端执行 `npx skills add MagicKidd/agentic-coding-workflow`，一键挂载分层黑箱 + 零剧透反审规程（[`SKILL.md`](skills/multi-agent-handoff/SKILL.md)）。 |
| **同一台 Mac 多模型重度协同**（告别剪贴板搬运工） | 用纯本地文件总线打通四端原生会话 + **Pulse** 5 秒实时看板；或先用 Python 3.11 标准库 10 秒零账号离线体验双盲门禁：<br>`git clone --depth 1 https://github.com/MagicKidd/agentic-coding-workflow.git && python3 -B -m unittest -v -s agentic-coding-workflow/projects/multi-agent-handoff/relay -p "test_review.py"` |

[![别让写出 Bug 的同一个 AI 会话批改自己的作业：同窗自审漏检 vs 四模型规则与双盲隔离抓虫](docs/assets/hero-workflow-demo.gif)](docs/assets/hero-workflow-demo.mp4)

<p align="center">
  <a href="docs/assets/hero-workflow-demo.mp4">观看 1600×900 高清视频</a> · <a href="projects/multi-agent-handoff/rules/README.md">查看全套规则加载说明</a> · <a href="projects/multi-agent-handoff/relay/test_review.py">双盲队列离线验证源码</a>
</p>

---

## 四模型专属规则：拒绝一份通用鸡汤

很多团队给所有 AI 贴同一句“请像资深架构师一样写高质量代码”，基本没用——因为四个主流模型在真实代码库里的**能力长板**和**典型翻车姿势**完全不同。

这里的规则全部从真实踩坑里逐条磨出：**把每个模型最擅长的活派给它，再用机械硬条款卡死它最爱犯的臭毛病**。每一份都可以**零依赖单独拷进你的项目**立刻生效：

![四大主流模型专属调教规则总览：3D 麻衣 Codex 重装主笔、大小姐 Claude 主架构师盲审、大白 Gemini 跨层统筹、hope DeepSeek 实诚核查](docs/assets/four-agent-rules.svg)

```sh
# 按你正在用的工具，一行命令把对应的专属工程规则拷进当前项目（也可直接点下方表格在线阅读）：
curl -fsSL https://raw.githubusercontent.com/MagicKidd/agentic-coding-workflow/master/projects/multi-agent-handoff/rules/personal/codex/AGENTS.md -o AGENTS.md
curl -fsSL https://raw.githubusercontent.com/MagicKidd/agentic-coding-workflow/master/projects/multi-agent-handoff/rules/personal/claude/CLAUDE.md -o CLAUDE.md
```

| 角色与适用客户端 | 团队长板定位 | 专属规则重点卡死了哪些“常见臭毛病” | 直接阅读 / 拷走 |
| --- | --- | --- | --- |
| **麻衣 · Codex**<br>OpenAI 模型 | **重装主笔 & 复杂架构落地**<br>主扛高复杂度系统设计与主线代码实现 | • **最小完整方案**：先删、合、复用再新增；愿用 `1–2%` 局部理论优势换更简代码与抗波动余量，达标即停手<br>• **动保护先溯源**：删改既有锁、兜底或默认配置前，必须先查清它在保护什么并做好备份<br>• **定稿前强制双自检**：① **工程控制论**（单点偶发失败会不会把全系统永久锁死、失去自恢复？）② **第一性原理**（防的是真生产风险，还是单测夹具假象？） | [个人工程原则 `AGENTS.md`](projects/multi-agent-handoff/rules/personal/codex/AGENTS.md)<br>[项目协作启动版](projects/multi-agent-handoff/rules/codex/AGENTS.md) |
| **大小姐 · Claude Opus**<br>Claude Code | **主架构师把关 & 零剧透反审**<br>把好钢留在刀刃上，专攻关键架构定夺与对抗挑刺 | • **好额度禁打杂**：默认主会话直办，严禁顺手重构健康无关代码，邻近优化一句话交给用户定夺<br>• **错前提写码前直接顶回**：对事严苛、对人友善；发现伪需求、过度设计或站不住的接口，动笔前直接提异议并给更简方案（协作中保留地道洛杉矶英语架构师风格）<br>• **抓可达崩溃链，禁代码洁癖**：反审先读直接调用方与隐藏不变量，必须证明“场景可达 + 不改的损害大于改的风险”，绝不按写法偏好卡人 | [个人工程原则 `CLAUDE.md`](projects/multi-agent-handoff/rules/personal/claude/CLAUDE.md)<br>[项目协作启动版](projects/multi-agent-handoff/rules/claude/CLAUDE.md) |
| **大白 · Gemini**<br>及独立分身 **小白**<br>Antigravity | **全局统筹、跨层排障 & 体验仿真**<br>守住用户原意边界，联动全新只读窗做用户视角仿真 | • **大胆跨层假设，一手证据求证**：主动排查“未填字段默认开启”、看似空配置的静默代理/钩子与端口锁争抢，未核实在真实调用链上绝不乱扣锅<br>• **本机能查严禁反问用户**：回复前过一遍所有问号，代码、配置、日志能低成本核实的先自查，只把真取舍与授权留给用户<br>• **传话零失真 + 独立「小白」体验窗**：交接保留用户原话防压缩变味，另开零剧透只读分身模拟真实用户体感；看板实标 `调用方式 · 模型 · 思考强度` | [个人工程原则 `engineering-habits.md`](projects/multi-agent-handoff/rules/personal/gemini/engineering-habits.md)<br>[项目协作启动版](projects/multi-agent-handoff/rules/gemini/engineering.md) |
| **hope · DeepSeek**<br>DeepSeek Harness | **清澈核查 & 交接漏洞审计**<br>按明确指派做规则核对、证据清点与查漏（经 Codex 复审放行） | • **清澈实诚，敢留空白**：每条判断强制标明证据等级（`实测 / 收据 / 自述 / 推断`），不知道就直说不知道，缺高阶证据直标“未验收”，绝不拿猜测顶替<br>• **有一说一，不造假问题**：审稿有漏洞一个不漏，没问题干脆说没问题，额外建议单列“非阻塞”，严禁为显认真硬挑刺<br>• **受控接棒与目录硬围栏**：绝不为消问号翻越当前任务目录或受限资料，产出经 Codex 复核后放行 | [个人工程原则 `AGENTS.md`](projects/multi-agent-handoff/rules/personal/deepseek/AGENTS.md)<br>[项目协作启动版](projects/multi-agent-handoff/rules/deepseek/AGENTS.md) |

除此之外，四端共用一份底层工程契约——[**团队共同规则 `team.md`**](projects/multi-agent-handoff/rules/team.md)，锁死三条跨模型铁律：
- **第一性原理 + 工程控制论**：细节缠成一团时先退一步核对前提；先让端到端主链路在硬约束下跑通，只打真瓶颈，非瓶颈模块够用留余量即停手，严防局部微调自嗨。
- **做事与说话物理分轨**：落盘代码、文档与跨端交接只把已核实内容写成定论（个人建议一律标“提案”，缺负责人或阈值标“待定”）；直接跟人对话省掉客套官话，直给判断结论与下一步。
- **五层证据严禁越级冒充**：`静态检查 → 离线夹具 → 真实模型/服务 → 实机环境 → 真人体验` 分层报账；单测全绿在涉及真机或真人体验时只能标“未实境验证”，绝不冒充最终放行。

---

## 为什么单靠好规则还不够：双路隔离盲审

哪怕单个模型的规则写得再严，只要**让写出代码的同一个上下文去审自己的改动**，它依然会顺着写码时的隐含假设一路绿灯。

看一个极简却高频翻车的真实并发重入场景——需求只有一句话：**“顾客叫到号以后，有十分钟来取餐。”**

| 时刻 | 真实线上发生的动作 | 同窗自审为什么十次有九次漏掉？ |
| --- | --- | --- |
| `12:00` | 顾客第一次叫到号，随后临时退出队列 | 作者会话按 `customer_id` 起了 `12:10` 到期回调，自查觉得“十分钟倒计时逻辑严密” |
| `12:02` | 同一顾客重新排队并再次叫到号 | 新取餐资格理应保留到 `12:12`，但写码会话默认“一人一次叫号”，根本不会往退出重排上想 |
| `12:10` | 第二次叫号才过去 **8 分钟** | `12:00` 留下的旧回调准时触发，因没核对本次叫号编号（`call_id`），直接把有效新资格提前误杀 |

要抓出这种“作者自己想不到”的盲区，核心不是再写更长的自检提示词，而是**物理切开上下文**：

![四套专属模型规则各司其职，冻结候选版本后分送两间全新隔离盲审室，并由本机文件总线与 Pulse 追踪真实回执](docs/assets/architecture-overview.svg)

1. **先冻结候选版本与用户原话**：主笔（Codex）停写交出固定版本，统筹（Gemini）原样封存用户最初的目标原话与边界，防止边审边改或传话失真。
2. **两间全新只读会话背靠背挑刺**：
   - **02A 黑箱回归窗（防重犯旧错，且防盯着题库凑答案）**：必须先独立答完 12 道通用可观察检查项并交卷，系统才解锁匹配当前模块的历史翻车旧题——防止先看到旧错把视野收窄。
   - **02B 零剧透反审窗（专抓预设盲区）**：只拿用户原话、边界与冻结代码，**不见任何题库、不见作者自评、不见统筹猜测**，像大小姐（Opus）一样专找“哪个假设在真实调用链上会塌”。
3. **漏答硬拦截与独立复验**：哪怕一份报告顺嘴提到了另一道题的编号，只要没正式作答，队列门禁照样拦截（见 [`test_review.py`](projects/multi-agent-handoff/relay/test_review.py)）；修完必须补齐“旧计时器不误杀新叫号 + 单次叫号满十分钟正常到期”双路独立验证才算闭环。

---

## 本机四端免粘贴总线与 Pulse 实时看板

如果你在同一台 Mac 上同时用 Codex 桌面端、Claude Code 终端、Antigravity（Gemini）和 DeepSeek Harness，手工切窗口复制粘贴不仅累，还会不小心把上一轮的推理污染带过去。

`projects/multi-agent-handoff` 提供了一条**零云端依赖的纯本地文件交接总线**与每 5 秒自动刷新的 **Pulse** 常驻看板：四个模型各自留在原生会话里收件、写加密已读回执、交答卷，严格区分**“已发 → 已读 → 已交齐答卷 → 统筹拍板 → 独立复测通过”**。

[![Pulse 实时看板展示本机派单、已读回执、隔离盲审与回传证据](docs/assets/multi-agent-pulse-demo.gif)](docs/assets/multi-agent-pulse-demo.mp4)

<p align="center">
  <a href="docs/assets/multi-agent-pulse-demo.mp4">观看 1600×900 高清视频</a> · <a href="projects/multi-agent-handoff/README.md">macOS 本机总线部署说明</a> · <a href="projects/multi-agent-handoff/pulse/README.md">Pulse 看板安装与配置</a>
</p>

| 你想深入哪一块 | 入口文档 |
| --- | --- |
| 拷走单模型 `AGENTS.md` / `CLAUDE.md` 或团队共同规则 | [四模型个人工作原则与项目启动规则总览](projects/multi-agent-handoff/rules/README.md) |
| 用命令行发起双盲复核、收齐答卷或断点续收 | [分层复核命令详解（`review launch` / `review collect`）](projects/multi-agent-handoff/relay/skill/review.md) |
| 在同一台 Mac 打通四个原生客户端自动收发件 | [macOS 接入指南、目录结构与配置影响范围](projects/multi-agent-handoff/README.md) |
| 在侧边栏实时盯多窗口进度与未交卷卡点 | [可选的 Pulse 常驻监控面板说明](projects/multi-agent-handoff/pulse/README.md) |

<details>
<summary>本地全量测试、安全边界、配置备份建议与开源许可</summary>

- **零外部依赖跑通全量测试**（Python 3.11+ 与 Node.js 22，共 68 项测试）：
  ```sh
  python3 -B -m unittest discover -s projects/multi-agent-handoff/relay
  node --test projects/multi-agent-handoff/relay/test_deepseek_desktop.mjs
  ```
- **隐私与触发边界**：日常闲聊绝不自动触发后台派单，总线也绝不扫描未获准的聊天历史；凭据、登录态与私有记忆始终留在原客户端环境。
- **实装前先备份**：运行 `install_local.py` 连接真实桌面/终端客户端前，请先在测试环境核对并备份 `~/.codex`、`~/.claude`、`~/.gemini`、`~/.dsh` 与 `~/Library/LaunchAgents`。
- 本项目基于 [MIT 许可证](LICENSE) 开源；仓库内演示视频、动图与架构矢量图均由 [`scripts/media/render.mjs`](scripts/media/render.mjs) 代码确定性渲染生成。

</details>
