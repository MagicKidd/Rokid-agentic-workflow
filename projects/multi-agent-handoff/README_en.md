# Local multi-agent handoff

[中文](README.md)

This standalone macOS project includes a filesystem-backed message bus, native client adapters, model-specific startup rules, and the Pulse project monitor. Tasks, read receipts and substantive replies stay linked to their originating project and session.

- [Personal Working Principles & Local Rules](rules/README_en.md#personal-working-principles--local-rules)
- [Client startup rules](rules/README_en.md)
- [Handoff procedures](relay/skill/SKILL_en.md)
- [Pulse setup and configuration](pulse/README_en.md)

## Try it in an isolated directory

Use Python 3.11+ and Node.js 22. These commands run fixture tests and build the panel.

```sh
python3 -B relay/relay.py --version
python3 -B -m unittest discover -s relay
node --test relay/test_deepseek_desktop.mjs
npm --prefix pulse ci
npm --prefix pulse run build
```

Register a disposable project without touching a live message directory.

```sh
demo_dir="$(mktemp -d)"
mkdir "$demo_dir/project"
python3 -B relay/relay.py --root "$demo_dir/bus" register-project demo --authorized-root "$demo_dir/project"
python3 -B relay/relay.py --root "$demo_dir/bus" projects
```

## Connect native clients

Use a test account and back up existing client configuration. The installer writes user-level rules, hooks, a CLI, three launchd workers and an Antigravity sidecar. Install compatible Codex, Claude Code, Antigravity and DeepSeek Harness clients before connecting them. Authentication and model access belong to each client. Select an available model with `--model` where supported; the published default IDs are examples.

```sh
export ANTIGRAVITY_PROJECT_DIR="/absolute/path/to/your/project"
python3 -B relay/install_local.py
agent-handoff register-project demo --authorized-root "$ANTIGRAVITY_PROJECT_DIR"
```

Use `agent-handoff bind --title 'Main'` only in the session intended to receive ordinary mail for that role. In an existing authorized worker session, run these commands from the project directory.

```sh
agent-handoff bind --title 'Worker' --assignment checkout
agent-handoff projects
agent-handoff inbox --unread
```

Check the session ID and `is_default`. An empty default stays empty. For a new worker, append `--assignment checkout` to the usual `new-window` arguments. The topic is a label. Address a cross-role `send` with `--topic checkout --to-session <id>`. For the same role, use the native client channel. Dispatch once. Verify delivery, reading and reply with a small authorized task.

Before a decision or handoff, run `agent-handoff inbox --unread` to list work across this session’s topics. Read originals by ID and apply authorized corrections first. A busy Codex session can pick up replies without an extra desktop queue entry. The bus retries the wake for unread replies and stops on read. Use `inbox --unread-topic checkout` for one topic.
