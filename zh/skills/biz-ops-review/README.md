# biz-ops-review · 商务与运营实战审稿 Skill

一个开箱即用的 Agent Skill：让 AI 化身**手机滑 3 秒嫌字多就关、看见技术黑话就犯困、明天要见客户且极其怕漏配背锅**的挑剔商务与运营，对产品发布页、宣传稿、HTML 演示页、运营方案做实战挑刺审核与复审，并内置一套完整的**单文件离线版本介绍页设计标杆与参考 HTML**。

## 范例效果图

![biz-ops-review 标杆参考页范例效果图](assets/preview-showcase.jpg)

## 小白一句话安装与使用（直接复制发给你的 AI 工具）

> **把下面这句话原样复制发给 Claude Code / Codex / Cursor / Antigravity：**
>
> `请从 https://github.com/MagicKidd/Rokid-agentic-workflow 克隆并把 zh/skills/biz-ops-review 整个文件夹安装到我本机对应的 AI skills 目录（Claude Code 放 ~/.claude/skills/biz-ops-review，Codex 放 ~/.codex/skills/biz-ops-review），装完后先告诉我怎么用，以后我说“商务审核”或“用 biz-ops-review 帮我审稿/做发布页”就直接按它执行。`

## 包含内容

```text
biz-ops-review/
├── SKILL.md                             # 核心审核角色、五道闸门、输出格式与复审收敛规则
├── agents/
│   └── openai.yaml                      # Codex / Agent Skills 展示元数据
├── references/
│   ├── release-page-standard.md         # 版本介绍 HTML 页 7 块完整设计规范
│   └── illustration-prompt-kit.md       # 标杆 14 图生图 Prompt 配方表（一键换自家产品图与 4 姿势角色）
├── assets/
│   ├── reference-benchmark.html         # 满血单文件离线标杆参考页（9 屏 8 弹窗 14 张 base64 内嵌图）
│   └── preview-showcase.jpg             # 范例效果图
└── README.md                            # 安装与使用说明
```

## 快速安装

把整个 `biz-ops-review` 文件夹放到你所用 AI 工具的 Skills 目录即可：

- **Claude Code**：复制到 `~/.claude/skills/biz-ops-review`（或项目级 `.claude/skills/biz-ops-review`）
- **Codex**：复制到 `~/.codex/skills/biz-ops-review`
- **Antigravity / Cursor / 其他支持 Agent Skills 标准的客户端**：复制到对应的 global/project `skills/biz-ops-review` 目录

## 使用方式

在对话中直接触发（普通写代码、技术方案评审不会误触发）：

- **审稿 / 挑刺**：
  - `用 /biz-ops-review 帮我审核这个版本发布页：path/to/release.html`（Claude Code）
  - `用 $biz-ops-review 从商务和运营视角审核这份宣传稿，要求禁提价格和未上线能力`（Codex）
  - 或直接说：`帮我做一次商务审核 / 运营审核，看看明天拿去见客户行不行`
- **按标杆制作或改版发布页**：
  - `按 biz-ops-review 里的标杆规范和参考 HTML，把这份发版文档改写成单文件离线版本介绍页`

## 特色亮点

1. **五道硬闸门**：3 秒信息减法、人话故事与内容红线、Apple 极简视觉与交互验货、真实手绘插图与陪伴角色验货、单文件离线交付与灵魂两问。
2. **明确分级与收敛**：固定输出「总判定 + P0 必改项 + P1 加分项（≤3）+ 实测与未覆盖边界」，复审默认最多 3 轮，拒绝无休止吹毛求疵。
3. **自带可交互标杆页**：双击打开 `assets/reference-benchmark.html` 即可看到完整的深色荧光绿科技视觉、前后对比切换、速率对比动效、术语 `?` 气泡、Apple 毛玻璃弹窗、漫画气泡伴读助手与本地保存 5 分钟打卡单。
