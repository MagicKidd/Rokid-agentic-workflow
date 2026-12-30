<p align="center">
  <a href="README.md">English</a> · <b>简体中文</b> · <a href="https://magickidd.github.io/agentic-coding-workflow/?lang=zh">互动演示</a> · <a href="projects/multi-agent-handoff/README.md">本机接入</a> · <a href="projects/multi-agent-handoff/rules/team.md">团队规则</a> · <a href="projects/multi-agent-handoff/relay/skill/review.md">复核命令</a>
</p>

# 别让写出漏洞的同一个 AI，自己给自己批改作业。

**Agentic Coding Workflow** 让 Codex、Claude Code、Gemini（Antigravity）和 DeepSeek Harness 在一台 Mac 上协作。通过本地文件交接同一个版本，开两个互不剧透的会话独立复核，再用 Pulse 看谁已读、谁还没交卷。

![四端](https://img.shields.io/badge/clients-4-6BFF4F?style=flat-square)
![离线演示](https://img.shields.io/badge/offline_demo-no_API_keys-6BFF4F?style=flat-square)
![实时看板](https://img.shields.io/badge/Pulse-live_monitor-6BFF4F?style=flat-square)
[![MIT](https://img.shields.io/badge/license-MIT-6BFF4F?style=flat-square)](LICENSE)

![麻衣和大白演示旧计时器怎样偷走两分钟，独立复核怎样发现问题](docs/assets/hero-workflow-demo.gif)

[高清短片](docs/assets/hero-workflow-demo.mp4) · [在线互动页](https://magickidd.github.io/agentic-coding-workflow/?lang=zh) · [离线单页](docs/index.html)

## 10 秒试跑，无需密钥，不改全局配置

<table><tr><th>本机跑一遍队列 · Python 3.11+</th><th>可选 · 安装协作技能</th></tr>
<tr><td valign="top">

```sh
git clone --depth 1 https://github.com/MagicKidd/agentic-coding-workflow.git
cd agentic-coding-workflow/projects/multi-agent-handoff/relay
python3 -B -m unittest -v test_review
```

下载完成后就能断网。看到两项测试和 <code>OK</code>，演示就跑通了。

</td><td valign="top">

```sh
npx skills add MagicKidd/agentic-coding-workflow
```

这一步需要 Node.js，会向你选择的位置写入[协作指南](skills/multi-agent-handoff/SKILL.md)。接入真实窗口另有安装步骤。

</td></tr></table>

[演示源码](projects/multi-agent-handoff/relay/test_review.py)在临时目录用模拟会话走真实文件队列。第一项派发两份任务、收回答卷、续发项目题并记录决定。第二项故意漏答一题。即便别处提过这道题的编号，项目卷也会等到补齐再发。

## 会漏掉的两分钟

“每次叫到号，顾客都有十分钟来取餐。”按顾客编号设个计时器，看起来没问题。要是同一个人退出后又排了一次呢？

![同窗自审放过的旧计时器，在两个独立会话中暴露了](docs/assets/yysb-before-after.jpg)

| 时刻 | 顾客做了什么 | 系统里发生了什么 |
|---|---|---|
| 12:00 | 第一次叫号，随后退出 | 旧计时器定在 12:10 |
| 12:02 | 重新排队，再次叫号 | 新资格应保留到 12:12 |
| 12:10 | 第二次叫号才过八分钟 | 旧计时器只看顾客编号，提前取消了新资格 |

到期时核对**本次叫号编号**。独立测试要看两件事，旧计时器不能取消新资格，只叫一次的顾客仍要满十分钟正常到期。取餐是讲解用的例子，离线命令验证的是协作交接。

## 同一版本，两份独立判断

![锁定版本，分开复核，大白核对原答与证据](docs/assets/yysb-mechanism-flow.jpg)

1. **黑箱窗防重犯。** 先按用户看得到的结果答完 12 道通用题，再由原窗口接收与项目、任务和阶段匹配的旧题。
2. **反审窗找盲点。** 同时拿到获准的原话、设计意图、边界和候选版本。两套题库、主笔自评、统筹猜测和另一份答卷都不送进去。反例要说清怎么触发、现有保护为何拦不住、用户会看到什么。
3. **统筹核对原答。** 如果代码已按次隔离，给出证据，保留原实现。拿不准就安排能分清对错的最小复验。核实过的问题留给下一轮查。

## 本机四端交接与实时看板

![五个角色在 Pulse 上演示派单、已读、独立复核与裁定](docs/assets/multi-agent-pulse-demo.gif)

[高清流程示意短片](docs/assets/multi-agent-pulse-demo.mp4) · Pulse 每 5 秒读取一次本机状态。第五个头像代表独立验收角色。进度环走完，仍要核对实际效果。

| 从演示到日常工作 | 入口 |
|---|---|
| 沿用自己的工具，先学方法 | [共享规则和四端个人工作原则](projects/multi-agent-handoff/rules/README.md) |
| 接入真实客户端 | [macOS 部署说明及配置影响](projects/multi-agent-handoff/README.md) |
| 派发任务、收件或恢复中断 | [复核操作与命令参数](projects/multi-agent-handoff/relay/skill/review.md) |
| 查看进展和未收齐的回件 | [可选的 Pulse 看板](projects/multi-agent-handoff/pulse/README.md) |

<details>
<summary>点开看演示边界、中断恢复、配置备份和许可</summary>

**已派发 → 已读 → 有效答卷收齐 → 统筹记录决定 → 独立验证结果**。每一步都要有各自的证据，设备、在线服务和真人体验仍需另行实测。

正式派单前，统筹核对授权和最新纠正，保留用户原话与设计意图，用英文写执行指令，准备两个全新独立会话。原始纠正和公开回应留在本机，只交给复核者获准材料。普通讨论不会派单，工具也不会在后台翻阅聊天。

<code>review launch</code> 可以限时等待。超时或中断后，用原轮次标识执行 <code>review collect</code> 接着收，无须整轮重发。新证据改变判断时保留原答，受影响部分另开新一轮。

接入前用测试账号，备份各端设置。安装脚本会写入用户规则、钩子、命令行工具、launchd 后台任务和 Antigravity 辅助程序。先用一件已授权的小任务确认收发。

[MIT 开源许可](LICENSE) · [媒体渲染脚本](scripts/media/)

</details>
