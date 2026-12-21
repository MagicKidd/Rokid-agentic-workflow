# 标杆 14 图生图 Prompt 配方表（`biz-ops-review` 配套）

> 使用本 Skill 按标杆**从零新建或改版你自己产品**的版本介绍页时，不要拿简陋 SVG/CSS 色块冒充成品手绘场景图，也不要直接沿用示例页里的虚构产品图。下方 **14 图为复刻满血标杆页时的完整顶配清单**，轻量单页可按实际屏数按需裁剪（不必每页强行凑齐 14 张）。直接套用下方 4 类标准 Prompt 模板，把 `【...】` 替换成你的业务内容，并可附带同包内置的独立风格参考图作为画风锚点，用任意主流文生图工具批量产出风格统一、比例干净的专属配图。

## 内置独立风格参考图（`../assets/style-refs/`）

为避免 AI 或生图工具去硬读 1.4 MB 的大 HTML 文件，本 Skill 已从标杆页拆出 4 张轻量化代表样图，**新建与改版均可直接读取或作为垫图风格参考**（仅参考画风与构图，勿直接把其中的虚构文案/画面塞进自家成品页）：

| 对应模板 | 参考图文件 | 用途说明 |
|---|---|---|
| 模板一：手绘业务场景图 | [scene-before-after.jpg](../assets/style-refs/scene-before-after.jpg) | 对齐 16:9 暖白纸底 `#FBF8F1`、黑线描边 + `#6BFF4F` 点缀与左右对比构图 |
| 模板二：手绘机制流程图 | [flowchart-steps.jpg](../assets/style-refs/flowchart-steps.jpg) | 对齐 16:9 暖白纸底、圆角手绘步骤框、箭头与醒目中文短标题风格 |
| 模板三：Hero 伴读主形象 | [hero-mascot.jpg](../assets/style-refs/hero-mascot.jpg) | 对齐 1:1 深海蓝底 `#151827` + 浅荧光绿边缘光 + 休闲卫衣 3D Q 版质感 |
| 模板四：悬浮伴读 4 姿势 | [companion-pose-hello.webp](../assets/style-refs/companion-pose-hello.webp) | 对齐透明底全身 Q 版角色比例、留白与同角色一致性 |

整体排版与深色画布观感另可直接查看 4 格视觉总览图：[preview-showcase.jpg](../assets/preview-showcase.jpg)。

## 如果当前环境没有文生图工具怎么办（防报错兜底）

很多用户的终端客户端（如默认 Claude Code / Codex）本机并未接入文生图工具。遇到这种情况时，**绝不要报“缺少参考图 / 无法生成配图”而直接中断任务**：

1. **先做完完整可交互初版**：照常按标杆把页面结构、真实文案、深色荧光绿配色、前后对比切换、Apple 毛玻璃弹窗、`?` 术语气泡和本地打卡单全部做好。
2. **插图位使用统一规范的「待补插图占位卡」**：保持 16:9（场景/流程图）或 1:1（Hero）占位比例，卡片里只展示清晰的图位编号、画面一句话说明与建议尺寸，**不画简陋 SVG/CSS 拼凑图，也不冒充成品图**。
3. **随页交付现成 Prompt 清单**：把本页实际需要的图位套入下方模板并填好业务内容后一并交给用户；用户用任意文生图工具出图后把图片丢回来，再由 AI 按文末压缩规范一键转 base64 内嵌成最终单文件离线 HTML。

---

## 标杆页面 14 图标准配置清单

| 编号 | 所在屏 | 类型 | 比例与格式建议 | 作用 |
|---|---|---|---|---|
| 1 | 首屏 Hero | 伴读角色主形象 | 1:1，深海蓝底 `#151827` | 定调品牌氛围，配合径向渐变融入深色画布 |
| 2 | 升级必读屏 | 手绘业务场景图 #1 | 16:9，暖白底 `#FBF8F1` | 直观画清“哪几步都做完才生效” |
| 3 | 核心能力一 | 手绘机制流程图 #1 | 16:9，暖白底 `#FBF8F1` | 3 步讲清底层能力如何转化为业务效果 |
| 4 | 核心能力一 | 手绘业务场景图 #2 | 16:9，暖白底 `#FBF8F1` | 以前 vs 新版左右分屏反差故事 |
| 5 | 核心能力二 | 手绘机制流程图 #2 | 16:9，暖白底 `#FBF8F1` | 展示对话/交互的分寸与分支节奏 |
| 6 | 核心能力二 | 手绘业务场景图 #3 | 16:9，暖白底 `#FBF8F1` | 展示主动引导与随时喊停的可控感 |
| 7 | 隐性综合体验 | 手绘业务场景图 #4 | 16:9，暖白底 `#FBF8F1` | 把“更连贯、更像真人、更懂意图”具象化 |
| 8 | 安全与护栏 | 手绘机制流程图 #3 | 16:9，暖白底 `#FBF8F1` | 并列三道护栏，让管理层/客户放心 |
| 9 | 安全与护栏 | 手绘业务场景图 #5 | 16:9，暖白底 `#FBF8F1` | 以前踩坑 vs 新版守住红线的实战对比 |
| 10 | 速度与稳态 | 手绘业务场景图 #6 | 16:9，暖白底 `#FBF8F1` | 直观表达高峰并发复用、人越多越顺 |
| 11–14 | 全页右下角悬浮 | 伴读角色 4 姿势 | 透明底 WebP（高 ~360px） | 随滚动切换：`hello` / `point` / `think` / `cheer` |

---

## 模板一：手绘业务场景图（6 张通用配方）

> 画风参考：[scene-before-after.jpg](../assets/style-refs/scene-before-after.jpg)

```text
Generate a crisp 16:9 editorial hand-drawn cartoon illustration on a clean warm off-white (#FBF8F1) paper background, using bold clean black ink outlines and minimal bright lime-green (#6BFF4F) accent fills (modern tech doodle style, spacious breathing room, crisp readable Simplified Chinese hand-lettering).
Scene: 【在这里用一句大白话写清画面内容，例如：左右分屏对比，左侧标“以前”画销售抱着一摞 30 页资料让客户打哈欠，右侧标“新版”画销售点开一张要点卡让客户竖起绿色大拇指并配胶囊标签“3 秒看懂亮点”】.
No cluttered backgrounds, no watermarks, no tiny unreadable text.
```

## 模板二：手绘机制流程图（3 张通用配方）

> 画风参考：[flowchart-steps.jpg](../assets/style-refs/flowchart-steps.jpg)

```text
Generate a crisp 16:9 editorial hand-drawn cartoon flowchart on a clean warm off-white (#FBF8F1) paper background, using bold clean black ink outlines and minimal bright lime-green (#6BFF4F) accent fills (modern tech doodle style, spacious, crisp readable Simplified Chinese hand-lettering).
Top title: "【6–12 字大白话标题，例如：让老板放心的三道硬护栏】".
Layout: 【写清 3 个横向圆角步骤框或 1 分 3 分支箭头，以及每个节点 6–10 字以内的简短中文标签】.
No clutter, no watermarks.
```

## 模板三：Hero 伴读主形象（1 张）

> 画风参考：[hero-mascot.jpg](../assets/style-refs/hero-mascot.jpg)

```text
Generate a clean 1:1 upper-body 3D chibi-style studio portrait of a cheerful brand guide mascot: 【定义你的品牌角色外观：发型、休闲卫衣/夹克穿搭（不要呆板西装）、手持代表你产品的极简发光物件】.
Isolated against a smooth deep dark navy background (#151827) with a subtle soft lime-green (#6BFF4F) rim glow behind the character. Clean minimalist keynote aesthetic, no text, no watermark.
```

## 模板四：右下角悬浮伴读 4 姿势（`hello` / `point` / `think` / `cheer`）

> 画风参考：[companion-pose-hello.webp](../assets/style-refs/companion-pose-hello.webp)

先固定一段角色外观描述（四张图保持完全一致，确保换姿势不换脸），再分别替换姿势句：

- **固定外观底稿**：`Full-body 3D chibi-style cheerful mascot character (【与 Hero 完全一致的发型、五官与休闲穿搭，配色呼应 #6BFF4F 点缀】). Centered full body, crisp silhouette, isolated on a completely flat pure solid white (#FFFFFF) background with ZERO floor shadow so it can be cleanly cut out as a transparent sticker.`
- **姿势 1（`hello` 打招呼）**：`Pose: waving cheerfully with one hand, warm welcoming smile.`
- **姿势 2（`point` 指重点）**：`Pose: pointing enthusiastically upward/sideways with index finger to highlight a key rule, confident smile.`
- **姿势 3（`think` 解术语）**：`Pose: slight head tilt, one finger resting thoughtfully on chin, curious friendly smile, tiny glowing lime-green lightbulb icon nearby.`
- **姿势 4（`cheer` 看完庆祝）**：`Pose: cheering happily with both arms raised up in celebration, joyful laughing expression, tiny lime-green star sparkles nearby.`

---

## 离线内嵌与压缩建议

1. **手绘场景/流程图**：统一缩放到宽 `1200–1280px`、JPEG `quality=82–85`，单张约 `60–110 KB`，既清晰又不让 HTML 臃肿。
2. **4 姿势透明伴读角色**：用纯白底外围洪泛去背（保留白色衣物内部不透明），缩放到高 `320–360px`、保存为透明 WebP，单张仅 `15–25 KB`。
3. **单文件打包**：全部转为 `data:image/jpeg;base64,...` 和 `data:image/webp;base64,...` 内嵌进单个 HTML，整页 14 张图总大小可稳定控制在 **1.0–1.5 MB**，直接发进工作群双击秒开不破图。
