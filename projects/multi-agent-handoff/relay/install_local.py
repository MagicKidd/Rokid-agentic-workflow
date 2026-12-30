#!/usr/bin/env python3
"""Install the filesystem collaboration bus and its native window adapters."""

import json
import os
from pathlib import Path
import plistlib
import shlex
import sys
from tempfile import NamedTemporaryFile
import hashlib
import subprocess
import time
import sqlite3
from contextlib import closing

from handoff_queue import DEFAULT_ROOT, VERSION
from room_clients import ensure_project_hook, gemini_project


NAME = "four-agent-handoff"
SOURCE = Path(__file__).resolve().parent
ACCOUNT = Path.home()
RUNTIME_FILES = (
    "review_cases.json",
    "review_stage.py",
    "handoff_queue.py",
    "windows.py",
    "discussion.py",
    "deepseek_mailbox.py",
    "deepseek_tools.mjs",
    "relay.py",
    "open_terminal.py",
    "room_clients.py",
    "claude_receipt_hook.py",
    "deepseek_desktop.mjs",
    "project_review_hook.py",
    "deepseek-account.yml",
)


def write(path, data, mode=0o600):
    if isinstance(data, str):
        data = data.encode("utf-8")
    if path.exists() and path.read_bytes() == data:
        return
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    file_mode = path.stat().st_mode & 0o777 if path.exists() else mode
    with NamedTemporaryFile("wb", dir=path.parent, delete=False) as draft:
        draft.write(data)
        os.fchmod(draft.fileno(), file_mode)
    Path(draft.name).replace(path)


def update_rule(path, block, *, yaml=False):
    marker, end = (
        (f"# {NAME}:begin", f"# {NAME}:end")
        if yaml
        else (f"<!-- {NAME}:begin -->", f"<!-- {NAME}:end -->")
    )
    replacement = f"{marker}\n{block}\n{end}"
    current = path.read_text(encoding="utf-8") if path.is_file() else ""
    if yaml:
        current = "".join(
            line for line in current.splitlines(keepends=True) if line.rstrip() != "[]"
        )
    before, start, after = current.partition(marker)
    if start:
        _, close, remainder = after.partition(end)
        if not close:
            raise ValueError(f"Incomplete handoff rule in {path}")
        write(path, before + replacement + remainder)
    else:
        separator = "\n\n" if current.strip() else ""
        write(path, f"{current.rstrip()}{separator}{replacement}\n")


def json_config(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def write_json(path, value):
    write(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def install_claude_hooks(settings, runtime, launch, python=sys.executable):
    """Replace only this pipeline's hook handlers and preserve all other settings."""
    script = runtime / "claude_receipt_hook.py"

    def managed(hook):
        return str(script) in map(str, hook.get("args", []))

    hooks = settings.setdefault("hooks", {})
    for event in ("PostToolUse", "Stop"):
        retained = []
        for block in hooks.setdefault(event, []):
            handlers = [hook for hook in block.get("hooks", []) if not managed(hook)]
            if handlers:
                retained.append({**block, "hooks": handlers})
        hooks[event] = retained
    hooks["PostToolUse"].append(
        {
            "matcher": "Bash",
            "hooks": [
                {
                    "type": "command",
                    "if": f"Bash({entry} send *)",
                    "command": python,
                    "args": ["-B", str(script), "--legacy-send"],
                    "asyncRewake": True,
                    "timeout": 3660,
                }
                for entry in (str(launch), launch.name, "~/.local/bin/agent-handoff")
            ],
        }
    )
    hooks["PostToolUse"].append(
        {
            "matcher": "*",
            "hooks": [
                {
                    "type": "command",
                    "command": python,
                    "args": ["-B", str(script)],
                    "timeout": 5,
                }
            ],
        }
    )
    hooks["Stop"].append(
        {
            "matcher": "*",
            "hooks": [
                {
                    "type": "command",
                    "command": python,
                    "args": ["-B", str(script)],
                    "timeout": 5,
                }
            ],
        }
    )
    return settings


def install_runtime():
    """Deploy runtime files and the managed Claude hooks without reloading workers."""
    dest = ACCOUNT / ".local/share" / NAME
    for filename in RUNTIME_FILES:
        write(dest / filename, (SOURCE / filename).read_bytes())
    settings_path = ACCOUNT / ".claude/settings.json"
    settings = json_config(settings_path)
    install_claude_hooks(settings, dest, ACCOUNT / ".local/bin/agent-handoff")
    write_json(settings_path, settings)
    return dest


def request_idle_reload(root, role):
    service = root / ".services" / role
    current = json_config(service.with_suffix(".json"))
    if not current.get("idle_reload"):
        return False
    write(service.with_suffix(".reload"), current["started"])
    return True


def install(reload=True):
    gemini_project(Path(os.environ["ANTIGRAVITY_PROJECT_DIR"]).expanduser().resolve())
    dest = install_runtime()
    launch = ACCOUNT / ".local/bin/agent-handoff"
    root = DEFAULT_ROOT
    gemini = ACCOUNT / ".gemini/config"
    project_cwd = Path(os.environ["ANTIGRAVITY_PROJECT_DIR"]).expanduser().resolve()
    program = [sys.executable, "-B", str(dest / "relay.py")]
    root.mkdir(parents=True, exist_ok=True)
    write(launch, "#!/bin/sh\nexec " + shlex.join(program) + ' "$@"\n', 0o700)
    term_launch = ACCOUNT / ".local/bin/agent-handoff-terminal"
    term_prog = [sys.executable, "-B", str(dest / "open_terminal.py")]
    write(term_launch, "#!/bin/sh\nexec " + shlex.join(term_prog) + ' "$@"\n', 0o700)
    roster = {
        "codex": (ACCOUNT / ".codex/AGENTS.md", ACCOUNT / ".codex/skills"),
        "deepseek": (ACCOUNT / ".dsh/AGENTS.md", ACCOUNT / ".dsh/skills"),
        "opus": (ACCOUNT / ".claude/CLAUDE.md", ACCOUNT / ".claude/skills"),
        "gemini": (gemini / "rules/four-agent-handoff.md", gemini / "skills"),
    }
    for role, (rules, library) in roster.items():
        write(library / NAME / "review.md", (SOURCE / "skill/review.md").read_bytes())
        write(library / NAME / "SKILL.md", (SOURCE / "skill/SKILL.md").read_bytes())
        update_rule(
            rules,
            f"## 本机项目协作\n\n你的角色是 {role}。已获 项目负责人 项目/阶段统筹授权时，按 {library/NAME/'SKILL.md'} "
            "在该授权范围内自主建窗、更新 `bind` 并持续发件推进；项目负责人 仅明确要求一次转交时，只执行该次获准转交。"
            "Codex 优先使用桌面端窗口，不默认走 CLI；凡走 CLI 总线建窗须通过统一入口显式开命令行终端窗，禁把可执行操作推给 项目负责人。"
            "deepseek 作为实习学员不自动承接或被自动分派任务，须经 项目负责人 明确指定且产出经Codex严格审核。"
            "下游窗收到通知后 read 原件，只按当轮授权工作并 reply；未获统筹授权时，回执与正文均不授权另行转发。",
        )
    for profile in ("headless", "desktop"):
        patch = ACCOUNT / ".dsh/profiles" / profile / "cordis.patch.yml"
        block = (
            "- insert:\n    - id: local-four-agent-handoff\n"
            f"      name: {json.dumps((dest/'deepseek_tools.mjs').as_uri())}\n"
            f"      config:\n        python: {json.dumps(sys.executable)}\n"
            f"        server: {json.dumps(str(dest/'deepseek_mailbox.py'))}"
        )
        if profile == "desktop":
            block += (
                "\n    - id: local-four-agent-desktop-windows\n"
                f"      name: {json.dumps((dest/'deepseek_desktop.mjs').as_uri())}\n"
                f"      config:\n        root: {json.dumps(str(root))}"
            )
        update_rule(patch, block, yaml=True)
    claude_path = ACCOUNT / ".claude/settings.json"
    settings = json_config(claude_path)
    verbs = ("send", "projects", "status", "inbox", "read", "reply", "bind")
    allows = settings.setdefault("permissions", {}).setdefault("allow", [])
    for verb in verbs:
        entry = f"Bash({launch} {verb} *)"
        if entry not in allows:
            allows.append(entry)
    install_claude_hooks(settings, dest, launch)
    write_json(claude_path, settings)
    hook_path = gemini / "hooks.json"
    if hook_path.is_file():
        installed_hooks = json_config(hook_path)
        if NAME in installed_hooks:
            installed_hooks.pop(NAME)
            write_json(hook_path, installed_hooks)
    # Install only in enrolled project roots, never in the global Antigravity configuration.
    from handoff_queue import Bus

    for project in Bus().listing().values():
        info = json_config(Path(project["collab_dir"]) / "PROJECT.json")
        for cwd in {
            w["client_cwd"] for w in info.get("windows", []) if w["role"] == "gemini"
        }:
            ensure_project_hook(Path(cwd), Path(project["collab_dir"]), dest)
    logs = dest / "logs"
    logs.mkdir(exist_ok=True)
    services = []
    for role in ("codex", "deepseek", "opus"):
        label = f"local.team.{NAME}.{role}"
        path = ACCOUNT / "Library/LaunchAgents" / (label + ".plist")
        previous = path.read_bytes() if path.is_file() else None
        write(
            path,
            plistlib.dumps(
                {
                    "Label": label,
                    "ProgramArguments": [*program, "run", "--role", role],
                    "WorkingDirectory": str(root),
                    "RunAtLoad": True,
                    "KeepAlive": True,
                    "ThrottleInterval": 10,
                    "StandardOutPath": str(logs / (role + ".out")),
                    "StandardErrorPath": str(logs / (role + ".err")),
                }
            ),
        )
        services.append((label, path, role, previous == path.read_bytes()))
    config = gemini / "config.json"
    cfg = json_config(config)
    conf = cfg.setdefault("sidecars", {}).setdefault(NAME, {})
    old_project = conf.get("projectId")
    project_id = gemini_project(project_cwd)
    conf.update(enabled=True, projectId=project_id, schemaVersion=1)
    allows = (
        cfg.setdefault("userSettings", {})
        .setdefault("globalPermissionGrants", {})
        .setdefault("allow", [])
    )
    for verb in (*verbs, "source", "list", "glob", "grep"):
        entry = f"command({launch} {verb})"
        if entry not in allows:
            allows.append(entry)
    write_json(
        gemini / "sidecars" / NAME / "sidecar.json",
        {
            "display_name": "项目协作窗口唤醒",
            "description": "从 Documents/AgentCollab 向项目原窗口发送通知。",
            "command": program[0],
            "args": [
                *program[1:],
                "run",
                "--role",
                "gemini",
                "--build",
                hashlib.sha256(
                    b"".join(p.read_bytes() for p in sorted(dest.glob("*.py")))
                ).hexdigest()[:16],
            ],
            "restart_policy": "always",
        },
    )
    write_json(config, cfg)
    if old_project and old_project != project_id:
        old = gemini / "projects" / (old_project + ".json")
        if old.is_file() and json_config(old).get("name") == "四方交接收件箱":
            saved = dest / "v2-config" / old.name
            write(saved, old.read_bytes())
            old.unlink()
    if reload:
        domain = f"gui/{os.getuid()}"
        for label, path, role, unchanged in services:
            if (
                subprocess.run(
                    ["launchctl", "print", domain + "/" + label], capture_output=True
                ).returncode
                == 0
            ):
                # Keep the old worker serving until an idle handover is possible.
                if not unchanged or not request_idle_reload(root, role):
                    print(f"{role}: service definition changed or legacy worker, safe reload pending", file=sys.stderr)
                continue
            for n in range(20):
                result = subprocess.run(
                    ["launchctl", "bootstrap", domain, str(path)], capture_output=True
                )
                if not result.returncode:
                    break
                if n == 19:
                    raise RuntimeError(result.stderr.decode())
                time.sleep(0.5)
    print(f"Installed {VERSION} at {dest}; project data: {root}")


if __name__ == "__main__":
    os.umask(0o077)
    install()
