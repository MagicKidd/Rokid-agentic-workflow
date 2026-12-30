# 本机多模型协作管线

[English](README_en.md)

管线把任务、指定会话、投递回执、已读和业务回信留在本地文件中。原生客户端适配器负责唤醒会话。Pulse 读取协作记录和配置，可在 Antigravity 的侧栏或全局视图展示。

- [各模型的个人工作原则与本地规则](rules/README.md#各模型的个人工作原则与本地规则)
- [按模型加载启动规则](rules/README.md)
- [发件、读件、回复与 CLI 窗口规范](relay/skill/SKILL.md)
- [Pulse 看板](pulse/README.md)

## 从干净目录验证

Python 3.11 或更新版本，Node.js 22，macOS 本机客户端适配。下面的检查使用临时数据和夹具，可以先离线了解入口。

```sh
python3 -B relay/relay.py --version
python3 -B -m unittest discover -s relay
node --test relay/test_deepseek_desktop.mjs
npm --prefix pulse ci
npm --prefix pulse run build
```

单独查看目录登记。以下命令只写新建的演示目录。

```sh
demo_dir="$(mktemp -d)"
mkdir "$demo_dir/project"
python3 -B relay/relay.py --root "$demo_dir/bus" register-project demo --authorized-root "$demo_dir/project"
python3 -B relay/relay.py --root "$demo_dir/bus" projects
```

## 接入真实窗口

现有 macOS 安装入口会创建或更新总线 CLI、用户启动规则块、客户端钩子、三个 launchd worker 和 Antigravity sidecar。先备份相关用户配置并于测试账户使用，确认 Codex CLI、Claude Code CLI、Antigravity 原生项目和 DeepSeek Harness 已安装，登录与模型权限由各客户端管理。该操作会用到所在账户的原生项目记录。

```sh
export ANTIGRAVITY_PROJECT_DIR="/absolute/path/to/your/project"
python3 -B relay/install_local.py
agent-handoff register-project demo --authorized-root "$ANTIGRAVITY_PROJECT_DIR"
```

只在需要成为默认收件人的窗口运行 `agent-handoff bind --title '主窗'`。假设已有一个获准的独立开发窗，在开发窗的项目目录运行下列命令。

```sh
agent-handoff bind --title 'Worker' --assignment checkout
agent-handoff projects
agent-handoff inbox --unread
```

核对会话号和 `is_default`。原来没有默认窗口时仍保持空缺。新建专窗可在原有 `new-window` 参数后加 `--assignment checkout`。议题名只做登记，不能用来寻址。跨角色派单时在 `send` 中加 `--topic checkout --to-session <会话号>`。同角色用客户端原生通道。只派一次。先用获准的小任务核实投递、已读与回信。

公开包中的模型默认值为示例，可在建窗或派单时通过 `--model` 指定账户可用的型号。

工作窗做关键决定或交接前，用 `agent-handoff inbox --unread` 一次查看发给本窗的各议题工作消息。按编号读原件，先处理获准的纠偏。忙碌的 Codex 窗口不再为每封工作回信增加桌面排队消息。未读时总线会重试唤醒。读过即停。 如只查一个议题，用 `inbox --unread-topic checkout`。
