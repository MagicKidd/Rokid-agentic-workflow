#!/usr/bin/env python3
"""Safe macOS Terminal launcher & single-driver monitor for CLI-created four-agent-handoff windows.

Security & concurrency invariants:
- Authoritative role/cwd/title are read ONLY from PROJECT.json (never trusted from raw caller text).
- session_id and project match strict allowlist regexes.
- client_cwd is realpath-verified to lie inside PROJECT.json authorized_roots and exist.
- Title is sanitized (control chars stripped) and never interpolated into shell syntax.
- Temp launcher script is created via mkstemp in system temp dir (outside project trees), chmod 0700,
  uses shlex.join for argv, and unlinks itself immediately upon exec.
- Single-driver gate checks bus state, flock locks (.turns/.dispatch), ps processes, and claude agents.
  In 'resume' mode, refuses to start if any active driver exists.
  In 'watch' mode (default for bus CLI new-window), opens a read-only live Terminal monitor immediately
  with zero write/lock contention, and re-checks the single-driver gate before interactive takeover.
"""

from __future__ import annotations

from contextlib import contextmanager
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import select
import shlex
import subprocess
import sys
import tempfile
import time

DEFAULT_ROOT = Path.home() / "Documents/AgentCollab"
TERMINAL_APP = "/System/Applications/Utilities/Terminal.app"
CODEX_BIN = Path.home() / ".local/bin/codex"
PYTHON_BIN = sys.executable

PROJECT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
SESSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{5,127}$")
ALLOWED_ROLES = ("codex", "opus")


def sanitize_title(raw: str) -> str:
    cleaned = "".join(ch for ch in str(raw or "") if ord(ch) >= 32 and ord(ch) != 127)
    cleaned = " ".join(cleaned.split())
    return cleaned[:120] or "agent-handoff"


def validate_project_name(project: str) -> str:
    if not isinstance(project, str) or not PROJECT_RE.fullmatch(project):
        raise ValueError(f"invalid project name: {project!r}")
    return project


def validate_session_id(session_id: str) -> str:
    if not isinstance(session_id, str) or not SESSION_RE.fullmatch(session_id):
        raise ValueError(f"invalid session_id format: {session_id!r}")
    return session_id


def claude_binary() -> str:
    root = Path.home() / "Library/Application Support/Claude/claude-code"
    if root.is_dir():
        files = sorted(
            root.glob("*/*/claude.app/Contents/MacOS/claude"),
            key=lambda p: tuple(int(x) for x in p.parents[4].name.split(".") if x.isdigit()),
            reverse=True,
        )
        if files:
            return str(files[0])
    fallback = Path.home() / ".local/bin/claude"
    if fallback.exists():
        return str(fallback)
    raise ValueError("Claude Code CLI binary is unavailable")


def codex_binary() -> str:
    if CODEX_BIN.exists():
        return str(CODEX_BIN)
    raise ValueError("Codex CLI binary is unavailable")


def resolve_window(root: Path, project: str, session_id: str) -> dict:
    validate_project_name(project)
    validate_session_id(session_id)

    canon_root = Path(os.path.realpath(str(root)))
    proj_entry = canon_root / project
    if proj_entry.is_symlink():
        raise ValueError(f"refusing symlink project directory: {proj_entry}")
    collab_dir = Path(os.path.realpath(str(proj_entry)))
    try:
        if os.path.commonpath([str(canon_root), str(collab_dir)]) != str(canon_root):
            raise ValueError(f"project directory escapes canonical root: {collab_dir}")
    except ValueError as exc:
        raise ValueError(f"project directory escapes canonical root: {collab_dir}") from exc

    project_json = collab_dir / "PROJECT.json"
    if project_json.is_symlink():
        raise ValueError(f"refusing symlink PROJECT.json: {project_json}")
    if not project_json.is_file():
        raise ValueError(f"PROJECT.json not found for project {project!r}: {project_json}")

    data = json.loads(project_json.read_text(encoding="utf-8"))
    windows = data.get("windows") or []
    match = next((w for w in windows if w.get("session_id") == session_id), None)
    if not match:
        raise ValueError(f"session_id {session_id!r} not registered in {project_json}")

    role = match.get("role")
    if role not in ALLOWED_ROLES:
        raise ValueError(
            f"role {role!r} does not use a CLI Terminal window (supported: {', '.join(ALLOWED_ROLES)})"
        )

    raw_cwd = match.get("client_cwd")
    if not isinstance(raw_cwd, str) or not raw_cwd.strip():
        raise ValueError("missing client_cwd in PROJECT.json")
    real_cwd = os.path.realpath(raw_cwd)
    if not os.path.isdir(real_cwd):
        raise ValueError(f"client_cwd does not exist as directory: {real_cwd}")

    auth_roots = data.get("authorized_roots") or []
    real_roots = [os.path.realpath(r) for r in auth_roots if isinstance(r, str) and r.strip()]
    if not real_roots:
        raise ValueError("PROJECT.json has no authorized_roots")
    contained = False
    for rr in real_roots:
        try:
            if os.path.commonpath([rr, real_cwd]) == rr:
                contained = True
                break
        except ValueError:
            continue
    if not contained:
        raise ValueError(f"client_cwd {real_cwd!r} is outside authorized_roots")

    return {
        "project": project,
        "collab_dir": str(collab_dir),
        "role": role,
        "session_id": session_id,
        "client_cwd": real_cwd,
        "title": sanitize_title(match.get("title") or f"{project} · {role}"),
    }


def _lock_held(path: Path) -> bool:
    if not path.exists():
        return False
    fd = None
    try:
        fd = os.open(str(path), os.O_RDONLY)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(fd, fcntl.LOCK_UN)
        return False
    except BlockingIOError:
        return True
    except OSError:
        return False
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass


@contextmanager
def acquire_driver_locks(collab_dir: Path, session_id: str):
    """Atomically acquire the same non-blocking flock files used by relay.py (.dispatch & .turns)."""
    validate_session_id(session_id)
    held = []
    try:
        for folder in (".dispatch", ".turns"):
            d = collab_dir / folder
            d.mkdir(parents=True, exist_ok=True)
            p = d / session_id
            if p.is_symlink():
                raise RuntimeError(f"refusing symlink lock path: {p}")
            stream = p.open("a", encoding="utf-8")
            try:
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                stream.close()
                raise RuntimeError(f"session_busy: {folder} lock held by another driver")
            held.append(stream)
        yield
    finally:
        for stream in reversed(held):
            try:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)
            except OSError:
                pass
            try:
                stream.close()
            except OSError:
                pass


def _bus_active_messages(collab_dir: Path, session_id: str) -> list[str]:
    reasons: list[str] = []
    topics_dir = collab_dir / "topics"
    if not topics_dir.is_dir():
        return reasons
    for state_file in topics_dir.glob("*/state/*.json"):
        try:
            st = json.loads(state_file.read_text(encoding="utf-8"))
        except Exception:
            continue
        if st.get("kind") != "request":
            continue
        if (st.get("target") or {}).get("session_id") != session_id:
            continue
        events_dir = state_file.with_suffix(".events")
        kinds: list[str] = []
        if events_dir.is_dir():
            for evf in sorted(events_dir.glob("*.json")):
                try:
                    ev = json.loads(evf.read_text(encoding="utf-8"))
                    if ev.get("kind"):
                        kinds.append(ev["kind"])
                except Exception:
                    continue
        if "replied" in kinds or "isolated" in kinds or "failed" in kinds:
            continue
        last_kind = kinds[-1] if kinds else "queued"
        if last_kind == "dispatching":
            reasons.append(f"bus_dispatching:{st.get('id', state_file.stem)}")
        elif last_kind == "read":
            reasons.append(f"bus_in_progress:{st.get('id', state_file.stem)}")
        elif last_kind == "uncertain" and "read" not in kinds:
            reasons.append(f"bus_uncertain_unread:{st.get('id', state_file.stem)}")
    return reasons


def _ps_lines() -> list[str]:
    try:
        out = subprocess.check_output(["ps", "-axo", "command="], text=True, timeout=5)
        return out.splitlines()
    except Exception:
        return []


def _claude_busy_sessions() -> set[str]:
    try:
        p = subprocess.run(
            [claude_binary(), "agents", "--json"],
            capture_output=True,
            text=True,
            timeout=8,
            check=True,
        )
        return {w.get("sessionId") for w in json.loads(p.stdout) if isinstance(w, dict) and w.get("sessionId")}
    except Exception:
        return set()


def session_busy_reasons(
    collab_dir: Path,
    role: str,
    session_id: str,
    *,
    check_locks: bool = True,
    ps_lines_fn=_ps_lines,
    claude_sessions_fn=_claude_busy_sessions,
) -> list[str]:
    reasons: list[str] = []
    reasons.extend(_bus_active_messages(collab_dir, session_id))
    if check_locks:
        if _lock_held(collab_dir / ".turns" / session_id):
            reasons.append("turn_lock_held")
        if _lock_held(collab_dir / ".dispatch" / session_id):
            reasons.append("dispatch_lock_held")

    lines = ps_lines_fn()
    if role == "codex":
        codex_pat = re.compile(rf"\bresume\b.*\b{re.escape(session_id)}\b")
        for line in lines:
            if "codex" in line and codex_pat.search(line) and "open_terminal.py" not in line:
                reasons.append("codex_process_active")
                break
    elif role == "opus":
        if session_id in claude_sessions_fn():
            reasons.append("claude_agent_busy")
        for line in lines:
            if "claude" in line and f"--resume {session_id}" in line and "open_terminal.py" not in line:
                reasons.append("claude_process_active")
                break
    return reasons


def resume_argv(role: str, session_id: str) -> list[str]:
    validate_session_id(session_id)
    if role == "codex":
        return [codex_binary(), "resume", "--no-daemon", session_id]
    if role == "opus":
        return [claude_binary(), "--resume", session_id]
    raise ValueError(f"unsupported role: {role}")


def build_launcher_script_content(argv: list[str], cwd: str | None = None) -> str:
    lines = ["#!/bin/sh", 'rm -f -- "$0"']
    if cwd is not None:
        lines.append(f"cd {shlex.quote(cwd)} || exit 1")
    lines.append("exec " + shlex.join(argv))
    return "\n".join(lines) + "\n"


def create_temp_command_script(argv: list[str], cwd: str | None = None) -> Path:
    fd, raw_path = tempfile.mkstemp(prefix="agent-handoff-term-", suffix=".command")
    try:
        os.fchmod(fd, 0o700)
        content = build_launcher_script_content(argv, cwd=cwd).encode("utf-8")
        os.write(fd, content)
    finally:
        os.close(fd)
    return Path(raw_path)


def _latest_bus_summary(collab_dir: Path, session_id: str) -> str:
    latest = None
    topics_dir = collab_dir / "topics"
    if not topics_dir.is_dir():
        return "暂无总线消息"
    for state_file in topics_dir.glob("*/state/*.json"):
        try:
            st = json.loads(state_file.read_text(encoding="utf-8"))
        except Exception:
            continue
        src_id = (st.get("source") or {}).get("session_id")
        tgt_id = (st.get("target") or {}).get("session_id")
        if session_id not in (src_id, tgt_id):
            continue
        ts = st.get("created_at") or ""
        if latest is None or ts > latest[0]:
            latest = (ts, st)
    if latest is None:
        return "已登记就绪，暂无总线消息"
    _, st = latest
    topic = st.get("topic", "?")
    num = st.get("number", "?")
    frm = st.get("from", "?")
    to = st.get("to", "?")
    summary = (st.get("summary") or "").strip()
    if summary:
        summary = " · " + summary[:70]
    return f"最近总线：[{topic} #{num}] {frm} → {to}{summary}"


def run_locked_resume(root: Path, project: str, session_id: str) -> int:
    info = resolve_window(root, project, session_id)
    collab_dir = Path(info["collab_dir"])
    role = info["role"]
    title = info["title"]
    cwd = info["client_cwd"]
    sys.stdout.write(f"\033]0;{title}\007")
    sys.stdout.flush()
    with acquire_driver_locks(collab_dir, session_id):
        busy = session_busy_reasons(collab_dir, role, session_id, check_locks=False)
        if busy:
            raise RuntimeError(f"session_busy: single-driver gate blocked resume ({', '.join(busy)})")
        argv = resume_argv(role, session_id)
        print(f">>> [{title}] 单驱动锁已就位，挂载交互会话：{shlex.join(argv)}\n", flush=True)
        r = subprocess.run(argv, cwd=cwd, check=False)
        return r.returncode


def run_attach_loop(root: Path, project: str, session_id: str) -> int:
    info = resolve_window(root, project, session_id)
    collab_dir = Path(info["collab_dir"])
    role = info["role"]
    title = info["title"]
    cwd = info["client_cwd"]

    # Set visible Terminal window title via OSC 0 (sanitized, control-char free)
    sys.stdout.write(f"\033]0;{title}\007")
    sys.stdout.flush()

    print("=" * 72)
    print(f"窗口名称 : {title}")
    print(f"协作角色 : {role}    项目 : {project}")
    print(f"工作目录 : {cwd}")
    print(f"会话编号 : {session_id}")
    print("=" * 72)
    print("说明：当前为只读监控视图（零锁冲突，不阻断总线自动派发）。")
    print("      [Enter] 在后台空闲时接管为交互式 CLI 会话（持总线单驱动锁；退出交互自动交回）")
    print("      [q + Enter] 退出监控窗口")
    print("-" * 72)

    last_line = ""
    while True:
        busy = session_busy_reasons(collab_dir, role, session_id)
        bus_msg = _latest_bus_summary(collab_dir, session_id)
        state_str = "后台运行中 (" + ", ".join(busy) + ")" if busy else "空闲就绪（可按 Enter 交互接管）"
        line = f"[{time.strftime('%H:%M:%S')}] 状态：{state_str} | {bus_msg}"
        if line != last_line:
            print(line, flush=True)
            last_line = line

        ready, _, _ = select.select([sys.stdin], [], [], 2.0)
        if not ready:
            continue
        cmd = sys.stdin.readline()
        if cmd == "" or cmd.strip().lower() == "q":
            print("已退出监控视图。")
            return 0

        try:
            with acquire_driver_locks(collab_dir, session_id):
                busy_now = session_busy_reasons(collab_dir, role, session_id, check_locks=False)
                if busy_now:
                    print(
                        f"[拒绝接管 · 单驱动保护] 会话当前非空闲：{', '.join(busy_now)}；请等待后台轮次完成后再按 Enter。",
                        flush=True,
                    )
                    continue
                argv = resume_argv(role, session_id)
                print(f"\n>>> 单驱动锁已就位，进入交互式会话：{shlex.join(argv)}\n", flush=True)
                subprocess.run(argv, cwd=cwd, check=False)
            print("\n<<< 已退出交互式会话，释放单驱动锁并交回总线自动驱动。\n", flush=True)
            last_line = ""
        except RuntimeError as e:
            print(f"[拒绝接管 · 单驱动保护] {e}", flush=True)


def open_terminal(
    root: Path,
    project: str,
    session_id: str,
    *,
    mode: str = "watch",
    dry_run: bool = False,
    script_path_self: Path | None = None,
) -> dict:
    info = resolve_window(root, project, session_id)
    collab_dir = Path(info["collab_dir"])
    role = info["role"]
    cwd = info["client_cwd"]
    busy = session_busy_reasons(collab_dir, role, session_id)
    self_script = str((script_path_self or Path(__file__)).resolve())

    if mode == "resume":
        if busy:
            raise RuntimeError(f"session_busy: single-driver gate blocked resume ({', '.join(busy)})")
        argv = [
            PYTHON_BIN,
            "-B",
            self_script,
            "--exec-resume",
            "--project",
            project,
            "--session",
            session_id,
        ]
        exec_cwd = cwd
    elif mode == "watch":
        argv = [
            PYTHON_BIN,
            "-B",
            self_script,
            "--attach-loop",
            "--project",
            project,
            "--session",
            session_id,
        ]
        exec_cwd = cwd
    else:
        raise ValueError(f"invalid mode: {mode!r}")

    result = {
        **info,
        "mode": mode,
        "busy_reasons": busy,
        "argv": argv,
        "terminal_app": TERMINAL_APP,
        "launched": False,
    }
    if dry_run:
        return result

    if not os.path.isdir(TERMINAL_APP):
        raise RuntimeError(f"macOS Terminal.app not found at {TERMINAL_APP}")

    script = create_temp_command_script(argv, cwd=exec_cwd)
    try:
        subprocess.run(["open", "-a", TERMINAL_APP, str(script)], check=True, timeout=15)
    except Exception:
        try:
            script.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    result["launched"] = True
    result["launcher_script"] = str(script)
    return result


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Safely open a visible macOS Terminal window for a CLI four-agent-handoff session."
    )
    ap.add_argument("--project", required=True, help="Registered project name in AgentCollab")
    ap.add_argument("--session", required=True, help="Registered session_id from PROJECT.json")
    ap.add_argument("--mode", choices=("watch", "resume"), default="watch")
    ap.add_argument("--dry-run", action="store_true", help="Validate and print plan without opening Terminal")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    ap.add_argument("--attach-loop", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--exec-resume", action="store_true", help=argparse.SUPPRESS)
    args = ap.parse_args(argv)

    # Production CLI is strictly pinned to canonical DEFAULT_ROOT (no caller-supplied root spoofing).
    root = Path(os.path.realpath(str(DEFAULT_ROOT)))
    try:
        if args.attach_loop:
            return run_attach_loop(root, args.project, args.session)
        if args.exec_resume:
            return run_locked_resume(root, args.project, args.session)
        res = open_terminal(root, args.project, args.session, mode=args.mode, dry_run=args.dry_run)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            status = "DRY-RUN OK" if args.dry_run else "OPENED TERMINAL"
            print(f"{status}: [{res['title']}] ({res['role']} {res['session_id']}) mode={res['mode']} cwd={res['client_cwd']}")
        return 0
    except RuntimeError as e:
        print(f"agent-handoff-terminal: {e}", file=sys.stderr)
        return 2
    except Exception as e:
        print(f"agent-handoff-terminal: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
