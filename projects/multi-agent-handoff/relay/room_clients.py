"""Native project window creation and two-line wakeup, without desktop focus changes."""

from contextlib import closing
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import select
import shutil
import shlex
import socket
import subprocess
import sys
from tempfile import NamedTemporaryFile
import time
from urllib.parse import urlsplit
import uuid

from handoff_queue import encode, load, lock, original_body, write
from windows import address, effort_level, model_name, title_text

HERE = Path(__file__).resolve().parent
CODEX = Path.home() / ".local/bin/codex"
CODEX_DESKTOP = Path(
    "/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex"
)
DSH = (
    Path.home()
    / "Applications/DeepSeek Harness.app/Contents/Resources/runtime/cli/bin/dsh"
)
AGENTAPI = Path.home() / ".gemini/antigravity/bin/agentapi"
LAUNCH = Path.home() / ".local/bin/agent-handoff"
CODEX_DEFAULT_MODEL = "gpt-5-codex"
CODEX_DEFAULT_EFFORT = "xhigh"
CODEX_EFFORTS = ("low", "medium", "high", "xhigh", "max", "ultra")
CODEX_MODEL_ARGS = (
    "-m",
    CODEX_DEFAULT_MODEL,
    "-c",
    f"model_reasoning_effort={json.dumps(CODEX_DEFAULT_EFFORT)}",
)
OPUS_DEFAULT_MODEL = "opus"
OPUS_DEFAULT_EFFORT = "medium"
OPUS_EFFORTS = ("low", "medium", "high", "xhigh", "max")
OPUS_MODEL_ARGS = ("--model", OPUS_DEFAULT_MODEL, "--effort", OPUS_DEFAULT_EFFORT)
_CLAUDE_BUSY_CACHE = {}


def codex_binary():
    return CODEX_DESKTOP if os.access(CODEX_DESKTOP, os.X_OK) else CODEX


def codex_model_args(model=None, effort=None):
    m = model_name(model) if model is not None else CODEX_DEFAULT_MODEL
    if effort is not None:
        e = effort_level(effort)
        if e not in CODEX_EFFORTS:
            raise ValueError(f"unsupported Codex reasoning effort: {effort!r}")
    else:
        e = CODEX_DEFAULT_EFFORT
    return ("-m", m, "-c", f"model_reasoning_effort={json.dumps(e)}")


def opus_model_args(model=None, effort=None):
    m = model_name(model) if model is not None else OPUS_DEFAULT_MODEL
    if effort is not None:
        e = effort_level(effort)
        if e not in OPUS_EFFORTS:
            raise ValueError(f"unsupported Opus reasoning effort: {effort!r}")
    else:
        e = OPUS_DEFAULT_EFFORT
    return ("--model", m, "--effort", e)


def _window_model_effort(s, bus):
    target = s["target"]
    m = target.get("model")
    e = target.get("effort")
    if not m or not e:
        try:
            pjson = bus.base(s["project"]) / "PROJECT.json"
            if pjson.is_file():
                live = load(pjson)
                win = next(
                    (
                        w
                        for w in live.get("windows", ())
                        if w.get("session_id") == target["session_id"]
                    ),
                    {},
                )
                m = m or win.get("model")
                e = e or win.get("effort")
        except (OSError, ValueError, KeyError):
            pass
    return m, e
OPUS_WORK_ALLOWED_TOOLS = (
    "mcp__relay__*",
    "Read",
    "Edit",
    "Write",
    "Glob",
    "Grep",
    "Bash(git status*)",
    "Bash(git diff*)",
    "Bash(git log*)",
    "Bash(git show*)",
    "Bash(git rev-parse*)",
    "Bash(git branch*)",
    "Bash(git worktree*)",
    "Bash(git add*)",
    "Bash(git commit*)",
    "Bash(git checkout*)",
    "Bash(git switch*)",
    "Bash(git merge-base*)",
    "Bash(git bundle*)",
    "Bash(git format-patch*)",
    "Bash(git apply*)",
    "Bash(git stash*)",
    "Bash(./gradlew *)",
    "Bash(python3 *)",
    "Bash(python3.11 *)",
    "Bash(bash -n *)",
    "Bash(shasum *)",
    "Bash(ls *)",
    "Bash(mkdir *)",
    "Bash(cp *)",
    "Bash(cat *)",
    "Bash(sed *)",
    "Bash(rg *)",
    "Bash(find *)",
    "Bash(agent-handoff *)",
    f"Bash({Path.home() / '.local/bin/agent-handoff'} *)",
    "Bash(readlink *)",
    "Bash(wc *)",
    "Bash(head *)",
    "Bash(tail *)",
)
OPUS_WORK_DISALLOWED_TOOLS = (
    "Bash(git push*)",
    "Bash(git reset --hard*)",
    "Bash(git clean*)",
    "Bash(rm -rf*)",
    "Bash(adb *)",
    "Bash(launchctl *)",
)


def ensure_project_hook(cwd, base, runtime=HERE):
    """Enroll a new Antigravity worktree before its first controlled review."""
    path = Path(cwd) / ".agents/hooks.json"
    handler = {
        "type": "command",
        "command": shlex.join(
            [sys.executable, "-B", str(runtime / "project_review_hook.py"), str(base)]
        ),
    }
    entry = {"PreToolUse": [{"matcher": "*", "hooks": [handler]}], "Stop": [handler]}
    with lock(base / ".lock"):
        hooks = json.loads(path.read_text()) if path.exists() else {}
        if hooks.get("four-agent-handoff") != entry:
            hooks["four-agent-handoff"] = entry
            write(path, encode(hooks))


def claude_binary():
    processes = subprocess.check_output(["ps", "-axo", "comm="], text=True)
    if not any(
        line.strip().endswith("/Claude.app/Contents/MacOS/Claude")
        for line in processes.splitlines()
    ):
        raise ValueError(
            "Claude App 未打开。请由 项目负责人 手动打开项目窗口，再从 BOARD.md 取件。"
        )
    root = Path.home() / "Library/Application Support/Claude/claude-code"
    files = sorted(
        root.glob("*/*/claude.app/Contents/MacOS/claude"),
        key=lambda p: tuple(map(int, p.parents[4].name.split("."))),
        reverse=True,
    )
    if not files:
        raise ValueError("Claude Code CLI is unavailable")
    return str(files[0])


def claude_busy(session, *, now=None, ttl=12):
    now = time.monotonic() if now is None else now
    if now < _CLAUDE_BUSY_CACHE.get("expires", 0):
        return session in _CLAUDE_BUSY_CACHE["sessions"]
    p = subprocess.run(
        [claude_binary(), "agents", "--json"],
        capture_output=True,
        text=True,
        check=True,
        timeout=10,
    )
    sessions = {w.get("sessionId") for w in json.loads(p.stdout)}
    _CLAUDE_BUSY_CACHE.clear()
    _CLAUDE_BUSY_CACHE.update(expires=now + ttl, sessions=sessions)
    return session in sessions


def gemini_api(method, body):
    url = urlsplit("http://" + os.environ.get("ANTIGRAVITY_LS_ADDRESS", ""))
    if url.hostname not in ("localhost", "127.0.0.1", "::1") or not url.port:
        raise ValueError("requires the Antigravity project shell or native sidecar")
    with closing(HTTPConnection(url.hostname, url.port, timeout=15)) as conn:
        conn.request(
            "POST",
            "/product.v1.ConversationService/" + method,
            json.dumps(body),
            {
                "Content-Type": "application/json",
                "Connect-Protocol-Version": "1",
                "x-antigravity-csrf-token": os.environ["ANTIGRAVITY_CSRF_TOKEN"],
            },
        )
        r = conn.getresponse()
        if r.status != 200:
            raise ValueError(f"ConversationService {method} returned {r.status}")
        obj = json.loads(r.read())
        return obj.get("conversation", obj)


def gemini_projects(cwd):
    target = Path(cwd).as_uri()
    projects = []
    for p in sorted((Path.home() / ".gemini/config/projects").glob("*.json")):
        conf = json.loads(p.read_text())
        for res in conf.get("projectResources", {}).get("resources", []):
            if res.get("gitFolder", res).get("folderUri") == target:
                projects.append(conf["id"])
                break
    return projects


def gemini_project(cwd):
    projects = gemini_projects(cwd)
    if len(projects) != 1:
        raise ValueError("client_cwd must identify one native Antigravity project")
    return projects[0]


def dsh_cmd(scope=None, discuss=True, title=None):
    argv = [
        str(DSH),
        "--profile",
        "headless",
        "--patch",
        str(HERE / "deepseek-account.yml"),
    ]
    patch = [
        {
            "id": "local-four-agent-handoff",
            "config": {
                "python": sys.executable,
                "server": str(HERE / "deepseek_mailbox.py"),
                "scope": scope,
                "discuss": discuss,
                "title": title,
            },
        },
        {"id": "headless-runner", "inject": ["headlessStartup", "relayWindowTools"]},
    ]
    if discuss:
        patch.extend(
            [
                {"id": "agent-instructions", "config": {"maxBytes": 0}},
                {"id": "skill-filesystem", "disabled": True},
            ]
        )
    # The runner loads its invocation-specific configuration before dispatch.
    import hashlib

    data = encode(patch)
    path = (
        Path.home()
        / ".local/share/four-agent-handoff/config"
        / (hashlib.sha256(data.encode()).hexdigest() + ".json")
    )
    write(path, data, immutable=True)
    return [
        *argv,
        "--patch",
        str(path),
        "--json",
        "--permission-mode",
        "read-only" if discuss else "workspace-write",
        "--approval-policy",
        "never",
    ]


def events(output):
    for line in output.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            yield event


def codex_rpc(method, params):
    with subprocess.Popen(
        [str(codex_binary()), "app-server", "--stdio"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    ) as p:
        try:
            for i, (m, args) in enumerate(
                (
                    ("initialize", {"clientInfo": {"name": "relay", "version": "3.1"}}),
                    (method, params),
                ),
                1,
            ):
                p.stdin.write(json.dumps({"id": i, "method": m, "params": args}) + "\n")
                p.stdin.flush()
                for line in p.stdout:
                    event = json.loads(line)
                    if event.get("id") == i:
                        if "error" in event:
                            raise ValueError(f"Codex {m}: {event['error']}")
                        break
                else:
                    raise ValueError("Codex app-server closed before acknowledgement")
                if i == 1:
                    p.stdin.write('{"method":"initialized"}\n')
            return event.get("result")
        finally:
            p.terminate()


def codex_create_desktop_window(cwd, title, *, model=None, effort=None, timeout=180):
    """Create a Codex Desktop-visible (source=vscode) thread with exact model and effort."""
    codex_model_args(model, effort)
    eff_model = model_name(model) if model is not None else CODEX_DEFAULT_MODEL
    eff_effort = effort_level(effort) if effort is not None else CODEX_DEFAULT_EFFORT
    prompt = f"登记本项目的「{title}」协作窗口。本轮只回复「已就绪」，不要调用任何工具。"
    deadline = time.monotonic() + timeout
    p = subprocess.Popen(
        [str(codex_binary()), "app-server", "--stdio"],
        cwd=cwd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        bufsize=0,
    )
    buf = bytearray()
    tid = None

    def send(obj):
        p.stdin.write((json.dumps(obj, ensure_ascii=False) + "\n").encode("utf-8"))
        p.stdin.flush()

    def read_event():
        fd = p.stdout.fileno()
        while True:
            nl = buf.find(b"\n")
            if nl != -1:
                raw = bytes(buf[:nl])
                del buf[: nl + 1]
                line = raw.decode("utf-8", errors="replace").strip()
                if not line:
                    continue
                try:
                    ev = json.loads(line)
                except ValueError:
                    continue
                if isinstance(ev, dict):
                    return ev
                continue
            rem = deadline - time.monotonic()
            if rem <= 0:
                raise TimeoutError("Codex app-server timed out creating desktop window")
            ready, _, _ = select.select([fd], [], [], min(rem, 5.0))
            if not ready:
                continue
            chunk = os.read(fd, 65536)
            if not chunk:
                err = p.stderr.read().decode("utf-8", errors="replace").strip()
                raise ValueError(
                    f"Codex app-server closed unexpectedly{(': ' + err[-300:]) if err else ''}"
                )
            buf.extend(chunk)

    def wait_response(req_id, method_name):
        while True:
            ev = read_event()
            if ev.get("id") == req_id and "method" not in ev:
                if "error" in ev:
                    raise ValueError(f"Codex {method_name}: {ev['error']}")
                return ev.get("result") or {}
            if "id" in ev and "method" in ev:
                send({"id": ev["id"], "result": {"decision": "decline"}})

    def best_effort_cleanup(method_name, req_id, thread_id):
        try:
            send({"id": req_id, "method": method_name, "params": {"threadId": thread_id}})
            end = min(deadline, time.monotonic() + 5.0)
            while time.monotonic() < end:
                fd = p.stdout.fileno()
                nl = buf.find(b"\n")
                if nl != -1:
                    raw = bytes(buf[:nl])
                    del buf[: nl + 1]
                    try:
                        ev = json.loads(raw.decode("utf-8", errors="replace"))
                    except ValueError:
                        continue
                    if isinstance(ev, dict) and ev.get("id") == req_id:
                        break
                    continue
                ready, _, _ = select.select([fd], [], [], max(0.0, end - time.monotonic()))
                if not ready:
                    break
                chunk = os.read(fd, 65536)
                if not chunk:
                    break
                buf.extend(chunk)
        except Exception:
            pass

    try:
        send(
            {
                "id": 1,
                "method": "initialize",
                "params": {"clientInfo": {"name": "four-agent-handoff", "version": "3.1"}},
            }
        )
        wait_response(1, "initialize")
        send({"method": "initialized"})

        send(
            {
                "id": 2,
                "method": "thread/start",
                "params": {
                    "cwd": str(cwd),
                    "model": eff_model,
                    "config": {"model_reasoning_effort": eff_effort},
                    "ephemeral": False,
                },
            }
        )
        start_res = wait_response(2, "thread/start")
        thread_obj = start_res.get("thread") or {}
        tid = thread_obj.get("id")
        if not tid:
            raise ValueError("Codex thread/start did not return a thread id")
        if start_res.get("model") and start_res.get("model") != eff_model:
            raise ValueError(
                f"Codex thread/start selected model {start_res.get('model')!r}, expected {eff_model!r}"
            )

        send({"id": 3, "method": "thread/name/set", "params": {"threadId": tid, "name": title}})
        wait_response(3, "thread/name/set")

        send(
            {
                "id": 4,
                "method": "turn/start",
                "params": {
                    "threadId": tid,
                    "model": eff_model,
                    "effort": eff_effort,
                    "input": [{"type": "text", "text": prompt}],
                },
            }
        )
        wait_response(4, "turn/start")

        while True:
            ev = read_event()
            if "id" in ev and "method" in ev:
                send({"id": ev["id"], "result": {"decision": "decline"}})
                continue
            if ev.get("method") == "turn/completed":
                params = ev.get("params") or {}
                if params.get("threadId") not in (None, tid):
                    continue
                turn = params.get("turn") or {}
                if turn.get("status") != "completed":
                    raise ValueError(
                        f"Codex desktop window bootstrap failed: {turn.get('error') or turn.get('status')}"
                    )
                break

        best_effort_cleanup("thread/unsubscribe", 5, tid)
        return address("codex", tid)
    except Exception:
        if tid:
            best_effort_cleanup("thread/delete", 99, tid)
            tid = None
        raise
    finally:
        try:
            if p.stdin:
                p.stdin.close()
        except OSError:
            pass
        p.terminate()
        try:
            p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait(timeout=5)


def new_window(role, cwd, title, *, model=None, effort=None):
    title = title_text(title)
    if (model is not None or effort is not None) and role not in ("codex", "opus"):
        raise ValueError(
            f"custom --model/--effort is only supported for codex and opus windows, not {role}"
        )
    prompt = f"登记本项目的「{title}」协作窗口。本轮只回复「已就绪」。"
    if role == "gemini":
        project = gemini_project(cwd)
        w = gemini_api("CreateConversation", {"title": title, "projectId": project})
        if (
            w["metadata"]["projectId"] != project
            or w.get("annotations", {}).get("title") != title
        ):
            raise ValueError("Antigravity created an unexpected project or title")
        return address(role, w["id"])
    if role == "codex":
        return codex_create_desktop_window(cwd, title, model=model, effort=effort)
    if role == "opus":
        s = str(uuid.uuid4())
        cmd = [
            claude_binary(),
            *opus_model_args(model, effort),
            "--print",
            "--tools",
            "",
            "--session-id",
            s,
            "-n",
            title,
            "--output-format",
            "stream-json",
            "--verbose",
        ]
    else:
        cmd = [*dsh_cmd(title=title), "-"]
    r = subprocess.run(
        cmd,
        cwd=cwd,
        input=prompt,
        text=True,
        capture_output=True,
        timeout=300,
        check=True,
    )
    ev = list(events(r.stdout))
    if role == "opus":
        if any(
            e.get("type") == "system"
            and e.get("session_id") == s
            and e.get("cwd") == str(cwd)
            for e in ev
        ):
            return s
    elif any(
        e.get("type") == "final" and e.get("reason", {}).get("kind") == "completed"
        for e in ev
    ):
        for e in ev:
            if e.get("type") == "session" and e.get("cwd") == str(cwd):
                return address(role, e["sessionId"])
    raise ValueError("client did not verify the newly created window")


def notice(s, *, foreground_cli=False):
    body = original_body(s)
    if s["to"] == "gemini" or foreground_cli:
        read = f"直接执行 {LAUNCH} read {s['id']}"
        reply = f"再执行 {LAUNCH} reply {s['id']} --from {s['to']} --summary '结论'"
    else:
        server = "four_agent_handoff" if s["to"] == "deepseek" else "relay"
        read = f"调用 mcp__{server}__read，id={s['id']}"
        reply = f"完成本轮授权工作后调用 mcp__{server}__reply"
    action = read + ("；" + reply if s["kind"] == "request" else "，只需收阅")
    if s["kind"] == "reply" and s["intent"].get("review_return"):
        action = read + "，原统筹按已有授权接续审核"
    snippet = (s.get("summary") or body).strip().splitlines()[0][:100]
    # For managed reviews use the scoped tools only. The notice itself grants no send authority.
    return f"{s['project']} · {s['topic']} · {s['from']} → {s['to']} · {snippet}\n原件 {s['path']} ｜ {action}。"


def dsh_desktop_connection(root):
    path = root / ".services/deepseek-desktop.sock"
    if not path.is_socket():
        return None
    sock = socket.socket(socket.AF_UNIX)
    try:
        sock.settimeout(2)
        sock.connect(str(path))
        sock.settimeout(None)
        return sock
    except (FileNotFoundError, ConnectionRefusedError):
        sock.close()
        return None
    except OSError:
        sock.close()
        raise


def dsh_desktop_running():
    program = str(DSH.parents[4] / "MacOS/DeepSeek Harness")
    commands = subprocess.check_output(["ps", "-axo", "command="], text=True)
    return any(line.strip() == program for line in commands.splitlines())


def dsh_desktop_dispatch(sock, state, content):
    destination = state["target"]
    request = {
        "id": state["id"],
        "project": state["project"],
        "mode": state["mode"],
        "session": destination["session_id"],
        "cwd": destination["client_cwd"],
        "content": content,
    }
    with sock, sock.makefile("rb") as reply:
        sock.sendall((json.dumps(request, ensure_ascii=False) + "\n").encode())
        response = json.loads(reply.readline(8192))
    if (
        response.get("id") != state["id"]
        or response.get("session") != request["session"]
    ):
        raise ValueError("DSH Desktop receipt does not match the request")
    return response


def command(s, bus):
    role = s["to"]
    target = s["target"]
    session = target["session_id"]
    cwd = target["client_cwd"]
    discuss = s["mode"] == "discuss"
    scope = s["id"]
    args = [
        "-B",
        str(HERE / "deepseek_mailbox.py"),
        "--root",
        str(bus.root),
        "--role",
        role,
        "--scope",
        scope,
    ]
    if role == "gemini":
        return [str(AGENTAPI), "send-message", session, notice(s)], None
    if role == "deepseek":
        argv = [*dsh_cmd(scope, discuss), "--session-id", session, "-"]
    elif role == "opus":
        win_model, win_effort = _window_model_effort(s, bus)
        mcp = {"mcpServers": {"relay": {"command": sys.executable, "args": args}}}
        argv = [
            claude_binary(),
            *opus_model_args(win_model, win_effort),
            "--print",
            "--output-format",
            "stream-json",
            "--verbose",
            "--resume",
            session,
            "-n",
            target["title"],
            "--mcp-config",
            json.dumps(mcp),
        ]
        if discuss:
            argv.extend(
                [
                    "--allowedTools",
                    "mcp__relay__*",
                    "--tools",
                    "",
                    "--strict-mcp-config",
                    "--setting-sources",
                    "",
                    "--permission-mode",
                    "dontAsk",
                ]
            )
        else:
            cwd_path = Path(cwd).resolve()
            project = load(bus.base(s["project"]) / "PROJECT.json")
            extra_roots = [
                str(root)
                for value in project["authorized_roots"]
                if not (root := Path(value).resolve()).is_relative_to(cwd_path)
            ]
            argv.extend(
                [
                    "--allowedTools",
                    *OPUS_WORK_ALLOWED_TOOLS,
                    "--disallowedTools",
                    *OPUS_WORK_DISALLOWED_TOOLS,
                    "--permission-mode",
                    "acceptEdits",
                    "--permission-prompts",
                    "none",
                ]
            )
            for root in extra_roots:
                argv.extend(["--add-dir", root])
    else:
        # Desktop threads can use a newer history format than the standalone CLI.
        binary = codex_binary()
        win_model, win_effort = _window_model_effort(s, bus)
        argv = [
            str(binary),
            "-a",
            "never",
            "-C",
            cwd,
            *codex_model_args(win_model, win_effort),
        ]
        if discuss:
            # All project reads go through the per-message tool; shell has no project/data grants.
            argv += [
                "-c",
                'default_permissions="relay_discuss"',
                "-c",
                'permissions.relay_discuss.filesystem={":root"="deny",":minimal"="read"}',
                "-c",
                "permissions.relay_discuss.network.enabled=false",
                "-c",
                'web_search="disabled"',
                "--disable",
                "hooks",
                "--disable",
                "plugins",
                "--disable",
                "multi_agent",
                "--disable",
                "multi_agent_v2",
                "--disable",
                "request_permissions_tool",
            ]
        argv += [
            "-c",
            "mcp_servers.relay.command=" + json.dumps(sys.executable),
            "-c",
            "mcp_servers.relay.args=" + json.dumps(args),
            "-c",
            'mcp_servers.relay.default_tools_approval_mode="approve"',
            "exec",
            "--skip-git-repo-check",
            "--json",
        ]
        if discuss:
            argv += ["--ignore-user-config"]
        argv += ["resume", session, "-"]
    return argv, notice(s)


def codex_queue_eligible(s, *, idle=False):
    """Updates can use the desktop queue only after a confirmed idle turn."""
    return (
        s["to"] == "codex"
        and s["mode"] == "work"
        and (idle or (s["kind"] == "request" and not s.get("remind")))
        and os.access(CODEX_DESKTOP, os.X_OK)
    )


def codex_queue_command(s):
    """Queue only a work turn into a desktop-owned Codex thread."""
    target = s["target"]
    if not codex_queue_eligible(s, idle=True):
        return None
    if not codex_queue_eligible(s):
        # A connected desktop can retain the writer even between turns.
        try:
            latest = codex_rpc("thread/turns/list", {
                "threadId": target["session_id"], "sortDirection": "desc", "limit": 1,
            })["data"][0]
            if latest["status"] != "completed" or not latest.get("completedAt"):
                return None
        except (OSError, ValueError, KeyError, IndexError, TypeError, subprocess.SubprocessError):
            return None
    return (
        [
            str(CODEX_DESKTOP),
            "queue",
            "--thread",
            target["session_id"],
            "--message",
            notice(s, foreground_cli=True),
        ],
        None,
    )


def codex_queue_receipt(s, output):
    words = output.strip().split()
    if (
        len(words) != 6
        or words[:2] != ["Queued", "message"]
        or words[3:6] != ["for", "thread", s["target"]["session_id"] + "."]
    ):
        return None
    try:
        return str(uuid.UUID(words[2]))
    except ValueError:
        return None


def delivered(s, output):
    role = s["to"]
    session = s["target"]["session_id"]
    if role == "gemini":
        envelope = json.loads(output).get("response", {}).get("sendMessage", {})
        return envelope.get("recipientId") == session and envelope.get(
            "content"
        ) == notice(s)
    ev = list(events(output))
    if role == "deepseek":
        return any(
            e.get("type") == "final"
            and e.get("sessionId") == session
            and e.get("reason", {}).get("kind") == "completed"
            for e in ev
        )
    if role == "opus":
        return any(
            e.get("type") == "result"
            and e.get("session_id") == session
            and not e.get("is_error")
            for e in ev
        )
    return any(
        e.get("type") == "thread.started" and e.get("thread_id") == session for e in ev
    ) and any(e.get("type") == "turn.completed" for e in ev)
