#!/usr/bin/env python3
"""Local project collaboration. Messages, replies and delivery history are ordinary files."""
import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

from handoff_queue import (
    Bus,
    DEFAULT_ROOT,
    VERSION,
    encode,
    load,
    lock,
    physical,
    stamp,
    write,
)
from deepseek_mailbox import FIELDS, call
from room_clients import (
    claude_busy,
    command,
    codex_queue_command,
    codex_queue_eligible,
    codex_queue_receipt,
    delivered,
    dsh_desktop_connection,
    dsh_desktop_dispatch,
    dsh_desktop_running,
    ensure_project_hook,
    events,
    gemini_api,
    gemini_projects,
    new_window,
    notice,
)
from windows import ROLES, SESSION_ENV, identity, label


CODEX_RETRY_DELAYS = (10, 30, 60, 300)


CODEX_QUEUE_LOST_ACK_PREFIX = (
    "native Codex session is busy and desktop queue receipt is unavailable"
)


def isolate(bus, s):
    base = bus.base(s["project"])
    path = base / ".dispatch" / s["target"]["session_id"]
    with lock(path, blocking=False), lock(base / ".lock"):
        status = bus.status(s)
        if status["wake"] not in ("dispatching", "uncertain"):
            raise ValueError("only an interrupted or uncertain wake can be isolated")
        active = base / ".turns" / s["target"]["session_id"]
        owns_turn = active.exists() and load(active)["id"] == s["id"]
        if owns_turn and s["to"] == "gemini":
            native = gemini_api(
                "GetConversation", {"conversationId": s["target"]["session_id"]}
            )
            if native["state"]["runState"] != "RUN_STATE_IDLE":
                raise ValueError("the addressed Antigravity turn is still running")
        bus.event(
            s,
            "isolated",
            reason="explicit isolation; original wake will not be repeated",
        )
        if owns_turn:
            active.unlink()


def dispatch(bus, s):
    base = bus.base(s["project"])
    w = s["target"]
    role = s["to"]
    path = base / ".dispatch" / w["session_id"]
    with lock(path, blocking=False) as fd, ExitStack() as resources:
        active = base / ".turns" / w["session_id"]
        now = datetime.now(timezone.utc).timestamp()
        with lock(base / ".lock"):
            status = bus.status(s)
            if status["wake"] != "queued" or status["read"]:
                return
            retry_state = status["retry"]
            if retry_state and retry_state.get("reason", "").startswith(
                CODEX_QUEUE_LOST_ACK_PREFIX
            ):
                # A previous relay may have queued this work before losing the ACK.
                bus.event(s, "uncertain", reason=retry_state["reason"])
                bus.clear_retry(s)
                bus._views(base)
                return
            if retry_state and now < retry_state["retry_after"]:
                return
            peers = [
                peer
                for peer in bus._states(base)
                if peer["target"]["session_id"] == w["session_id"]
                and peer["id"] != s["id"]
            ]
            if any(
                peer["wake"] == "dispatching"
                or (peer["wake"] == "uncertain" and not peer["read"])
                or (
                    peer["wake"] == "queued"
                    and peer["retry"]
                    and now < peer["retry"]["retry_after"]
                    and not (
                        codex_queue_eligible(s) and not codex_queue_eligible(peer)
                    )
                )
                for peer in (bus.status(row) for row in peers)
            ):
                return
        if role == "codex":
            lines = subprocess.check_output(
                ["ps", "-axo", "command="], text=True
            ).splitlines()
            if any(
                "codex" in line.split(" exec ", 1)[0]
                and " exec " in line
                and ("resume " + w["session_id"]) in line
                for line in lines
            ):
                return
        if role == "opus" and claude_busy(w["session_id"]):
            return
        if role == "gemini":
            projects = gemini_projects(w["client_cwd"])
            if not projects:
                raise ValueError("client_cwd must identify a native Antigravity project")
            native = gemini_api("GetConversation", {"conversationId": w["session_id"]})
            if native["metadata"]["projectId"] not in projects:
                raise ValueError(
                    "native Antigravity project differs from frozen destination"
                )
            if native["state"]["runState"] != "RUN_STATE_IDLE":
                return
            if s["mode"] == "discuss":
                ensure_project_hook(w["client_cwd"], base)
        desktop = dsh_desktop_connection(bus.root) if role == "deepseek" else None
        if desktop:
            resources.enter_context(desktop)
            prompt = notice(s)
        elif role == "deepseek" and bus.root == DEFAULT_ROOT and dsh_desktop_running():
            raise ValueError("waiting for the DSH Desktop relay to become ready")
        else:
            argv, prompt = command(s, bus)
        with lock(base / ".lock"):
            if bus.status(s)["read"]:
                return
            if retry_state:
                bus.set_retry(s, **{**retry_state, "phase": "dispatching"})
            else:
                bus.event(s, "dispatching", session=w["session_id"], version=VERSION)
            write(
                active,
                encode(
                    {
                        "id": s["id"],
                        "mode": s["mode"],
                        "project": s["project"],
                        "session": w["session_id"],
                    }
                ),
            )
        env = {
            k: v
            for k, v in os.environ.items()
            if k not in (*SESSION_ENV.values(), "CLAUDECODE")
        }
        env["RELAY_MANAGED_TURN"] = s["id"]
        success = False
        retry = False
        try:
            if desktop:
                receipt = dsh_desktop_dispatch(desktop, s, prompt)
                success = receipt.get("status") == "completed"
                retry = receipt.get("status") == "busy"
                reason = receipt.get("reason") or "DSH Desktop native turn completed"
            else:
                proc = subprocess.run(
                    argv,
                    input=prompt,
                    cwd=w["client_cwd"],
                    env=env,
                    capture_output=True,
                    text=True,
                    pass_fds=(fd,),
                )
                success = proc.returncode == 0 and delivered(s, proc.stdout)
                retry = (
                    proc.returncode != 0
                    and role == "codex"
                    and "already has an active writer" in proc.stderr.lower()
                    and not any(
                        e.get("type") == "thread.started" for e in events(proc.stdout)
                    )
                )
                reason = (
                    "native entry accepted"
                    if success
                    else (
                        "native Codex session is busy; retry when idle"
                        if retry
                        else f"native receipt missing or mismatched (exit {proc.returncode})"
                    )
                )
                if retry and not bus.status(s)["read"]:
                    queued = codex_queue_command(s)
                    if queued and not bus.status(s)["read"]:
                        queue_argv, queue_input = queued
                        # Once submission starts, a missing ACK cannot authorize replay.
                        retry = False
                        proc = subprocess.run(
                            queue_argv,
                            input=queue_input,
                            cwd=w["client_cwd"],
                            env=env,
                            capture_output=True,
                            text=True,
                            timeout=20,
                            pass_fds=(fd,),
                        )
                        queue_id = (
                            codex_queue_receipt(s, proc.stdout)
                            if proc.returncode == 0
                            else None
                        )
                        if queue_id:
                            with lock(base / ".lock"):
                                bus.event(
                                    s, "desktop_queued", session=w["session_id"],
                                    queue_id=queue_id,
                                )
                            success = True
                            reason = (
                                "native desktop queue accepted the foreground work turn "
                                f"as {queue_id}"
                            )
                        else:
                            reason = (
                                "Codex Desktop queue ACK missing or mismatched "
                                f"(exit {proc.returncode})"
                            )
                if not success and not retry:
                    print(
                        f"{s['id']}: {reason}: {proc.stderr[-300:]}",
                        file=sys.stderr,
                        flush=True,
                    )
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            reason = str(exc)
        with lock(base / ".lock"):
            if bus.status(s)["read"]:
                # The native call returned after the recipient had already fetched the message.
                bus.event(s, "fetched", session=w["session_id"])
                bus.clear_retry(s)
                if role != "gemini" and active.exists():
                    active.unlink()
                bus._views(base)
                return
            if success:
                bus.clear_retry(s)
                bus.event(s, "sent", reason=reason)
            elif retry:
                attempt = (retry_state or {}).get("attempt", 0) + 1
                delay = CODEX_RETRY_DELAYS[min(attempt - 1, len(CODEX_RETRY_DELAYS) - 1)]
                bus.set_retry(
                    s,
                    phase="retry",
                    attempt=attempt,
                    retry_after=datetime.now(timezone.utc).timestamp() + delay,
                    reason=reason,
                )
            else:
                bus.clear_retry(s)
                bus.event(s, "uncertain", reason=reason)
            if role != "gemini" and active.exists():
                active.unlink()
            bus._views(base)


def work(bus, role, once=False):
    stop = False

    def quit_worker(*_):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGTERM, quit_worker)
    signal.signal(signal.SIGINT, quit_worker)
    started = stamp()
    reload_request = bus.root / ".services" / f"{role}.reload"
    print(f"four-agent-handoff {VERSION} {role} pid={os.getpid()}", flush=True)
    write(
        bus.root / ".services" / (role + ".json"),
        encode(
            {"pid": os.getpid(), "version": VERSION, "role": role,
             "started": started, "idle_reload": not once and role != "gemini"}
        ),
    )
    while not stop:
        # Only a request for this worker can yield to its KeepAlive supervisor.
        if not once and reload_request.is_file() and reload_request.read_text() == started:
            reload_request.unlink(missing_ok=True)
            break
        for name in bus.listing():
            try:
                base = bus.base(name)
                states = bus.snapshot(base)
            except (KeyError, TypeError, OSError, ValueError) as exc:
                record = bus.root / ".services" / f"{role}-{name}-availability.json"
                issue = {"project": name, "reason": str(exc)}
                if not record.exists() or load(record) != issue:
                    write(record, encode(issue))
                continue
            ready = []
            for s in states:
                if stop or s["to"] != role:
                    continue
                try:
                    status = bus.status(s)
                except (KeyError, TypeError, ValueError, OSError) as exc:
                    record = base / ".services" / f"{role}-availability.json"
                    issue = {"id": s["id"], "reason": str(exc)}
                    if not record.exists() or load(record) != issue:
                        write(record, encode(issue))
                    continue
                if status["wake"] == "dispatching":
                    try:
                        with lock(
                            base / ".dispatch" / s["target"]["session_id"],
                            blocking=False,
                        ), lock(base / ".lock"):
                            if bus.status(s)["wake"] == "dispatching":
                                sid = s["target"]["session_id"]
                                if bus.has_read_receipt(s, sid):
                                    bus.event(s, "fetched", session=sid)
                                else:
                                    bus.event(s, "uncertain", reason="worker exited without a native receipt")
                                bus.clear_retry(s)
                                bus._views(base)
                    except BlockingIOError:
                        pass
                elif status["wake"] == "queued" and not status["read"]:
                    ready.append(s)
            for s in ready:
                if stop:
                    break
                try:
                    dispatch(bus, s)
                except BlockingIOError:
                    pass
                except (
                    OSError,
                    ValueError,
                    KeyError,
                    subprocess.SubprocessError,
                ) as exc:
                    # Pre-dispatch failures leave the message available for pull and future native readiness.
                    record = base / ".services" / f"{role}-availability.json"
                    issue = {"id": s["id"], "reason": str(exc)}
                    if not record.exists() or load(record) != issue:
                        write(record, encode(issue))
        if once:
            break
        time.sleep(2)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    cli.add_argument("--version", action="version", version=VERSION)
    sub = cli.add_subparsers(dest="action", required=True)
    for name, (fields, required) in FIELDS.items():
        a = sub.add_parser(name)
        for k, typ in fields.items():
            if k == "id" and name != "send":
                a.add_argument("id")
            elif name == "send" and k == "file":
                a.add_argument("--file", help="Authorized file or - for approved UTF-8 text from stdin")
            elif name == "read" and k in ("offset", "limit"):
                a.add_argument("--" + k, type=int, help="Page the original by Unicode characters from offset 0")
            elif name == "projects" and k == "project":
                a.add_argument("project", nargs="?")
            else:
                arg = "--" + k.replace("_", "-")
                if typ["type"] == "boolean":
                    a.add_argument(arg, action="store_true", default=None)
                else:
                    a.add_argument(
                        arg,
                        required=k in required,
                        type=int if typ["type"] == "integer" else str,
                    )
        if name == "bind":
            a.add_argument("--default", action="store_true")
        if name != "projects":
            a.add_argument("--from", "--role", "--for", dest="role", choices=ROLES)
    c = sub.add_parser("register-project")
    c.add_argument("project")
    c.add_argument("--authorized-root", action="append", required=True)
    new = sub.add_parser("new-window")
    new.add_argument("--project", required=True)
    new.add_argument("--role", choices=ROLES, required=True)
    new.add_argument("--client-cwd", type=Path, required=True)
    new.add_argument("--title", required=True)
    new.add_argument("--assignment", type=label, help="Record the task topic without changing default delivery")
    new.add_argument("--model")
    new.add_argument("--effort")
    run = sub.add_parser("run")
    run.add_argument("--role", choices=ROLES, required=True)
    run.add_argument("--once", action="store_true")
    run.add_argument("--build", help="installed sidecar revision")
    iso = sub.add_parser("isolate-interrupted")
    iso.add_argument("id")
    review = sub.add_parser("review", help="Prepare or record an independent handoff review from JSON on stdin")
    review.add_argument("step", choices=("launch", "collect", "start", "note", "prepare", "receive", "supplement", "decide", "finish", "status"))
    args = cli.parse_args(argv)
    bus = Bus(args.root)
    try:
        action = args.action
        if action == "review":
            import review_stage
            print(encode(review_stage.run(bus, args.step, json.load(sys.stdin))).rstrip())
            return
        if action == "run":
            work(bus, args.role, args.once)
            return
        if action == "register-project":
            bus.configure(args.project, args.authorized_root)
            return
        if action == "new-window":
            bus.locate(Path.cwd(), args.project)
            p = bus.locate(args.client_cwd, args.project)
            if (args.model is not None or args.effort is not None) and args.role not in (
                "codex",
                "opus",
            ):
                raise ValueError(
                    f"custom --model/--effort is only supported for codex and opus windows, not {args.role}"
                )
            nw_kwargs = {}
            if args.model is not None:
                nw_kwargs["model"] = args.model
            if args.effort is not None:
                nw_kwargs["effort"] = args.effort
            s = new_window(
                args.role, args.client_cwd.resolve(), args.title, **nw_kwargs
            )
            result = bus.bind(
                p,
                args.role,
                s,
                args.client_cwd,
                args.title,
                assignment=args.assignment,
                model=args.model,
                effort=args.effort,
            )
        elif action == "isolate-interrupted":
            isolate(bus, bus.find(args.id))
            result = args.id
        elif action == "bind" and args.default and args.assignment is not None:
            cli.error("Use either --assignment or --default")
        elif action == "projects":
            result = call(
                bus, action, {"project": args.project}, None, None, Path.cwd()
            )
        elif action == "status" and not args.role:
            result = bus.status(bus.find(args.id))
        else:
            role, session = identity(args.role)
            fields = {
                k: getattr(args, k)
                for k in FIELDS[action][0]
                if getattr(args, k, None) is not None
            }
            if action in ("send", "reply") and fields.get("file") == "-":
                if "body" in fields:
                    raise ValueError("choose --body or --file -")
                del fields["file"]
                fields["body"] = sys.stdin.buffer.read().decode("utf-8")
            active = bus.active(role, session)
            scope = active["id"] if active and active["mode"] == "discuss" else None
            result = call(bus, action, fields, role, session, Path.cwd(), scope)
        if action == "read" and (args.offset is not None or args.limit is not None):
            sys.stdout.buffer.write(result.encode("utf-8"))
            return
        print(result if isinstance(result, str) else encode(result).rstrip())
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        cli.exit(2, f"agent-handoff: {exc}\n")


if __name__ == "__main__":
    os.umask(0o077)
    main()
