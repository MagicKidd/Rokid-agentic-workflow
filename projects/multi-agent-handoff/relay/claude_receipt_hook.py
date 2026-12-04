"""Wake the same registered foreground Claude window for unread handoffs."""

import json
import os
from pathlib import Path
import shlex
import sys
import time
import uuid

from handoff_queue import Bus, encode, load, lock, write
from room_clients import LAUNCH, notice


SCAN_INTERVAL = 60


def sent_by_window(event, session):
    if (
        not session
        or session != event.get("session_id")
        or event.get("tool_name") != "Bash"
        or event.get("hook_event_name") != "PostToolUse"
    ):
        return
    cmd = shlex.split(event.get("tool_input", {}).get("command", ""))
    if len(cmd) < 2 or cmd[1] != "send":
        return
    if cmd[0] != LAUNCH.name and Path(cmd[0]).expanduser() != LAUNCH:
        return
    value = event.get("tool_response")
    value = value.get("stdout") if isinstance(value, dict) else value
    try:
        return str(uuid.UUID(value.strip()))
    except (ValueError, AttributeError):
        return


def _registered_base(bus, session):
    try:
        session = str(uuid.UUID(session))
    except (TypeError, ValueError):
        return
    for name in bus.listing():
        base = bus.base(name)
        info = load(base / "PROJECT.json")
        if any(
            window.get("role") == "opus" and window.get("session_id") == session
            for window in info.get("windows", [])
        ):
            return base


def _state_path(bus, session):
    return bus.root / ".services/claude-foreground" / f"{uuid.UUID(session)}.json"


def _unread(bus, base, session):
    return sorted(
        (
            state
            for state in bus.snapshot(base)
            if state["to"] == "opus"
            and state["target"]["session_id"] == session
            and not bus.status(state)["read"]
        ),
        key=lambda state: (state["created_at"], state["number"]),
    )


def _claim(bus, base, session, *, now, scan=False, interval=SCAN_INTERVAL):
    path = _state_path(bus, session)
    with lock(bus.root / ".services/claude-foreground.lock"):
        state = load(path) if path.exists() else {"last_scan": 0, "reminded": []}
        if scan and now - state.get("last_scan", 0) < interval:
            return
        unread = _unread(bus, base, session)
        unread_ids = {message["id"] for message in unread}
        reminded = [key for key in state.get("reminded", []) if key in unread_ids]
        state = {
            "last_scan": now if scan else state.get("last_scan", 0),
            "reminded": reminded,
        }
        message = next((row for row in unread if row["id"] not in reminded), None)
        if message:
            state["reminded"].append(message["id"])
        write(path, encode(state))
        return message


def _claim_specific(bus, message, session):
    base = _registered_base(bus, session)
    if (
        not base
        or message["to"] != "opus"
        or message["target"]["session_id"] != session
        or bus.status(message)["read"]
    ):
        return
    path = _state_path(bus, session)
    with lock(bus.root / ".services/claude-foreground.lock"):
        state = load(path) if path.exists() else {"last_scan": 0, "reminded": []}
        if message["id"] in state.get("reminded", []):
            return
        state.setdefault("reminded", []).append(message["id"])
        write(path, encode(state))
    return message


def foreground_notice(bus, event, session, *, now=None, interval=SCAN_INTERVAL):
    """Return one synchronous Claude hook response, or stay completely silent."""
    base = _registered_base(bus, session)
    event_name = event.get("hook_event_name")
    if not base or event_name not in ("Stop", "PostToolUse"):
        return
    if event_name == "Stop" and event.get("stop_hook_active"):
        return
    message = _claim(
        bus,
        base,
        session,
        now=time.time() if now is None else now,
        scan=event_name == "PostToolUse",
        interval=interval,
    )
    if not message:
        return
    text = notice(message, foreground_cli=True)
    if event_name == "Stop":
        return {"decision": "block", "reason": text}
    return {
        "hookSpecificOutput": {
            "hookEventName": event_name,
            "additionalContext": text,
        }
    }


def wake_notice(bus, key, session, seconds=3600):
    request = bus.find(key)
    if (
        not _registered_base(bus, session)
        or request["from"] != "opus"
        or request["source"]["session_id"] != session
    ):
        return
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        reply = bus.status(request)["reply_id"]
        if reply:
            message = _claim_specific(bus, bus.find(reply), session)
            return notice(message, foreground_cli=True) if message else None
        time.sleep(2)


def _event_session(event):
    env_sid = os.environ.get("CLAUDE_CODE_SESSION_ID")
    stdin_sid = event.get("session_id")
    try:
        env_normalized = str(uuid.UUID(env_sid)) if env_sid else None
        stdin_normalized = str(uuid.UUID(stdin_sid)) if stdin_sid else None
    except (TypeError, ValueError, AttributeError):
        return
    if env_normalized and stdin_normalized and env_normalized != stdin_normalized:
        return
    return env_normalized or stdin_normalized


def main(argv=None):
    if os.environ.get("RELAY_MANAGED_TURN"):
        return
    event = json.load(sys.stdin)
    session = _event_session(event)
    if not _registered_base(Bus(), session):
        return
    event = {**event, "session_id": session}
    if argv and "--legacy-send" in argv:
        key = sent_by_window(event, session)
        if key:
            message = wake_notice(Bus(), key, session)
            if message:
                print(message, file=sys.stderr)
                raise SystemExit(2)
        return
    response = foreground_notice(Bus(), event, session)
    if response:
        print(json.dumps(response, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:])
