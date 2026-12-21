# biz-ops-review · 商务与运营实战审稿 & 发布页标杆 Skill

一个开箱即用的 Agent Skill：既能让 AI 化身**手机滑 3 秒嫌字多就关、看见技术黑话就犯困、明天要见客户且极其怕漏配背锅**的挑剔商务与运营，对产品发布页、宣传稿、HTML 演示页、运营方案做实战挑刺审核与复审；也能直接按内置的**独立视觉参考图、7 块设计规范、14 图生图配方表与单文件离线标杆 HTML**，帮你**从零新建或改版**同款版本介绍页。

## 范例效果图

![biz-ops-review 标杆参考页范例效果图](assets/preview-showcase.jpg)

## 小白一句话安装与使用（直接复制发给你的 AI 工具）

> **把下面这句话原样复制发给 Claude Code / Codex / Cursor / Antigravity：**
>
> `请从 https://github.com/MagicKidd/Rokid-agentic-workflow 克隆并把 zh/skills/biz-ops-review 整个文件夹（含 references/ 与 assets/style-refs/ 等全部参考图与标杆页）完整安装到我本机对应的 AI skills 目录（Claude Code 放 ~/.claude/skills/biz-ops-review，Codex 放 ~/.codex/skills/biz-ops-review），装完后核对文件是否齐全并告诉我怎么用，以后我说“商务审核”或“用 biz-ops-review 帮我新建/改版发布页”就直接按它执行。`

## 包含内容

```text
biz-ops-review/
├── SKILL.md                                     # 双模式（审稿 + 新建/改版制作）规则、五道闸门与兜底机制
├── agents/
│   └── openai.yaml                              # Codex / Agent Skills 展示元数据
├── references/
│   ├── release-page-standard.md                 # 版本介绍 HTML 页 7 块完整设计规范
│   └── illustration-prompt-kit.md               # 标杆 14 图生图配方表 + 无生图工具兜底说明
├── assets/
│   ├── preview-showcase.jpg                     # 4 屏视觉总览效果图（必看视觉锚点）
│   ├── style-refs/                              # 4 张独立轻量化画风参考图（供 AI 直读或生图垫图）
│   │   ├── scene-before-after.jpg               # 手绘业务场景参考（16:9）
│   │   ├── flowchart-steps.jpg                  # 手绘机制流程参考（16:9）
│   │   ├── hero-mascot.jpg                      # 首屏伴读主形象参考（1:1）
│   │   └── companion-pose-hello.webp            # 透明悬浮伴读角色参考
│   └── reference-benchmark.html                 # 满血单文件离线标杆参考页（9 屏 8 弹窗 14 张 base64 内嵌图）
└── README.md                                    # 安装与使用说明
```

## 快速安装

务必把**整个 `biz-ops-review` 文件夹**（不要只复制单个 `SKILL.md`）放到你所用 AI 工具的 Skills 目录：

- **Claude Code**：复制到 `~/.claude/skills/biz-ops-review`（或项目级 `.claude/skills/biz-ops-review`）
- **Codex**：复制到 `~/.codex/skills/biz-ops-review`
- **Antigravity / Cursor / 其他支持 Agent Skills 标准的客户端**：复制到对应的 global/project `skills/biz-ops-review` 目录

## 使用方式

在对话中直接触发（普通写代码、技术方案评审不会误触发）：

- **模式 A｜审稿 / 挑刺（只读）**：
  - `用 /biz-ops-review 帮我审核这个版本发布页：path/to/release.html`（Claude Code）
  - `用 $biz-ops-review 从商务和运营视角审核这份宣传稿，要求禁提价格和未上线能力`（Codex）
  - 或直接说：`帮我做一次商务审核 / 运营审核，看看明天拿去见客户行不行`
- **模式 B｜从零新建 / 改版发布页**：
  - `用 biz-ops-review 按内置参考图和标杆规范，根据这份发版文档从零新建一个单文件离线版本介绍页`
  - `按 biz-ops-review 标杆，把这份旧宣传页改版成同款深色荧光绿单文件演示页`
  - > **没有安装文生图工具也能正常用**：环境里没有画图工具时，Skill 不会报错中断，而是先完整交付页面文案、视觉与全部交互，并在插图位给出规范占位卡 + 现成生图 Prompt 清单，等你补图后再一键内嵌成最终单文件版。

## 特色亮点

1. **审稿 + 新建双模式打通**：不管是从零做一个全新版本发布页、改写旧稿，还是挑刺审稿，统一启用同一套视觉参考图、7 块规范与五道硬闸门。
2. **独立画风参考图 + 完整离线标杆页**：既提供 4 张可直接读取/垫图的轻量画风样图和 4 格总览图，也自带双击即可交互体验的满血单文件参考页 `assets/reference-benchmark.html`。
3. **无生图工具不卡死、复审最多 3 轮收敛**：审稿固定输出「总判定 + P0 必改项 + P1 加分项（≤3）+ 实测边界」且最多 3 轮收敛；新建时无生图工具自动走规范占位卡 + Prompt 清单兜底，开箱不踩坑。
