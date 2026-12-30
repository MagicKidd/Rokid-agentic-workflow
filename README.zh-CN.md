<p align="center">
  <a href="README.md">English</a> · <b>简体中文</b> · <a href="projects/multi-agent-handoff/README.md">本机接入</a> · <a href="projects/multi-agent-handoff/rules/team.md">团队规则</a> · <a href="projects/multi-agent-handoff/relay/skill/review.md">复核命令</a> · <a href="projects/multi-agent-handoff/pulse/README.md">Pulse 看板</a>
</p>

# Agentic Coding Workflow

**锁定候选版本，分开独立复核，用本地文件回执核验每一步结论。**

[![客户端](https://img.shields.io/badge/Codex_·_Claude_Code_·_Gemini_·_DeepSeek-1B1E31?style=flat-square)](#快速试用) [![离线演示](https://img.shields.io/badge/offline_demo-zero_API_keys-183C28?style=flat-square)](#快速试用) [![看板](https://img.shields.io/badge/Pulse-5s_live_monitor-1F2E3D?style=flat-square)](#pulse) [![许可](https://img.shields.io/badge/license-MIT-2A3348?style=flat-square)](LICENSE)

[![12:10 旧计时器提前误杀 12:12 新资格：对比同窗自审与双路隔离独立复核](docs/assets/hero-workflow-demo.gif)](docs/assets/hero-workflow-demo.mp4)

[高清原片](docs/assets/hero-workflow-demo.mp4) · [离线队列测试](projects/multi-agent-handoff/relay/test_review.py) · [协作技能文件](skills/multi-agent-handoff/SKILL.md)

左侧展示写出补丁的同一个会话自查代码时如何顺着既有假设漏掉边界；右侧将固定候选版本发给两间全新隔离会话（两阶段黑箱回归检查 + 零剧透独立反审），并通过本地文件回执区分“已派发、已读、已交卷与独立复验”。

## 快速试用

仅需 Python 3.11+ 标准库即可在临时目录跑通完整双盲派发与漏答门禁（无需模型账号、客户端或后台常驻服务），也可一行命令安装便携协作技能。

| 10 秒离线跑通双盲复核队列 | 安装便携协作技能 |
| --- | --- |
| `git clone --depth 1 https://github.com/MagicKidd/agentic-coding-workflow.git && python3 -B -m unittest -v -s agentic-coding-workflow/projects/multi-agent-handoff/relay -p "test_review.py"` | `npx skills add MagicKidd/agentic-coding-workflow` |
| 在临时目录运行真实本地消息队列与模拟复核（`2/2 OK`） | 按需挂载 [`skills/multi-agent-handoff/SKILL.md`](skills/multi-agent-handoff/SKILL.md) |

在 [`test_review.py`](projects/multi-agent-handoff/relay/test_review.py) 中，第一个用例走完双路派发、收回通用卷、解锁匹配的项目历史旧题并记录裁定；第二个用例故意漏答一题——即使其他回答提到了该题编号，后续项目卷仍会保持拦截，直到补齐为止。

## 为什么要拆成独立会话？

| 常见翻车原因 | 同窗自审或人工复制粘贴传话 | 本机隔离多智能体交接 |
| --- | --- | --- |
| 共享思维盲区 | 作者的解释直接把复核者带进同一假设 | 全新只读会话只拿获准的目标原话、边界和冻结候选版本。 |
| 盯着题库凑答案 | 先看到旧错容易漏掉新盲点 | 黑箱窗先答完 12 道通用题才解锁项目旧题；反审窗完全不见两套题库。 |
| 把“已读”当“验收” | 打开消息与真正修好混为一谈 | 本地文件分别记录已派发、已读回执、有效答卷、统筹裁定与独立复测。 |

![锁定候选版本与原意，黑箱窗与零剧透反审窗隔离核查，由本地总线与 Pulse 追踪回执](docs/assets/architecture-overview.svg)

## 经典案例：会漏掉的两分钟

> “顾客叫到号以后，有十分钟来取餐。”

| 时刻 | 顾客动作 | 仅按 `customer_id` 计时的后果 |
| --- | --- | --- |
| `12:00` | 第一次叫号，随后退出 | 排定 `12:10` 到期回调 |
| `12:02` | 重新排队后再次叫号 | 新取餐资格应保留到 `12:12` |
| `12:10` | 距第二次叫号仅过去八分钟 | 旧 `12:10` 回调仍按同一顾客编号生效，提前取消新资格 |

到期操作核对本次叫号编号（`call_id`）即可隔离新旧资格；独立测试需同时证明旧计时器不会误杀新资格，且只叫一次的顾客仍满十分钟正常到期。

## Pulse

### 本机四端交接总线与实时看板

在同一台 Mac 上，让 Codex、Claude Code、Antigravity 中的 Gemini 和 DeepSeek Harness 各自留在原生会话里工作。本地文件总线关联原件、校验已读回执与业务回信，**Pulse** 每 5 秒轮询本机状态展示谁在忙、谁还没交卷。

[![Pulse 实时看板展示本机派单、已读回执、隔离盲审与回传证据](docs/assets/multi-agent-pulse-demo.gif)](docs/assets/multi-agent-pulse-demo.mp4)

[高清原片](docs/assets/multi-agent-pulse-demo.mp4) · [macOS 接入说明与测试套件](projects/multi-agent-handoff/README.md) · [Pulse 看板配置](projects/multi-agent-handoff/pulse/README.md)

| 你想做的事 | 从这里开始 |
| --- | --- |
| 沿用现有工具，先引入分工与复核方法 | [共享团队规则与四模型个人工作原则](projects/multi-agent-handoff/rules/README.md) |
| 在本机打通 Codex、Claude Code、Gemini 与 DeepSeek 原生窗口 | [macOS 部署说明及用户配置影响范围](projects/multi-agent-handoff/README.md) |
| 让统筹派发复核、收回答卷或恢复中断任务 | [分层复核命令说明（`review launch` / `review collect`）](projects/multi-agent-handoff/relay/skill/review.md) |
| 实时查看项目推进与未收齐答卷 | [可选的 Pulse 常驻侧栏与全局看板](projects/multi-agent-handoff/pulse/README.md) |

<details>
<summary>验收边界、中断恢复、配置备份与开源许可</summary>

- **已派发 → 已读 → 有效答卷收齐 → 统筹记录决定 → 独立验证结果。** 每一步都有各自的文件证据；涉及真实设备、在线服务或真人使用体验的结论，仍须独立实测。
- 普通讨论不会触发后台派单，总线也不会翻阅聊天记录。统筹保留用户原话与设计意图，执行指令统一用英文下发，只向审核会话发送获准材料。
- 前台执行 `review launch` 可限时等待回信；超时或中断后用原编号执行 `review collect` 即可续收，无须重发整轮。收尾时若有新证据改变了题目，保留原答卷并对受影响部分另开一轮。
- 使用 Python 3.11+ 与 Node.js 22 离线运行全量本地测试：
  ```sh
  python3 -B -m unittest discover -s projects/multi-agent-handoff/relay
  node --test projects/multi-agent-handoff/relay/test_deepseek_desktop.mjs
  ```
- 运行 `install_local.py` 接入真实客户端前，请使用测试账户并先备份各客户端配置（`~/.codex`、`~/.claude`、`~/.gemini`、`~/.dsh` 与 `~/Library/LaunchAgents`）。
- 本项目采用 [MIT 许可证](LICENSE) 开源；演示动图与矢量图由 [`scripts/media/render.mjs`](scripts/media/render.mjs) 确定性渲染生成。

</details>
