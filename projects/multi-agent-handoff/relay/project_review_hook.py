"""Project-local Antigravity hook. Ordinary windows stay on their own native policy."""

import json
from pathlib import Path
import shlex
import sys

from handoff_queue import Bus, encode, load, lock, stamp, write
from room_clients import LAUNCH
from windows import address

PASS = {"decision": "allow"}
DENY = {
    "decision": "deny",
    "reason": "本轮为只读评审。请用 agent-handoff read/source/list/glob/grep/reply 访问本消息及授权资料。",
}


def guard(bus, event, base=None):
    stop = event.get("hookEventName") == "Stop"
    neutral = {} if stop else PASS
    try:
        session = address("gemini", event.get("conversationId"))
    except (ValueError, TypeError):
        return neutral
    if base is None:
        current = bus.active("gemini", session)
        if not current:
            return neutral
        base = bus.base(current["project"])
    marker = base / ".turns" / session
    if not marker.is_file():
        return neutral
    current = load(marker)
    if stop:
        if event.get("fullyIdle") and not event.get("continuationActive"):
            with lock(base / ".lock"):
                if marker.exists() and load(marker) == current:
                    marker.unlink()
        return neutral
    if current.get("mode") != "discuss":
        return neutral
    tool = event.get("toolCall", {})
    if tool.get("name", "").lower() == "run_command":
        args = tool.get("args", {})
        line = args.get("CommandLine", "")
        try:
            cmd = shlex.split(line)
        except ValueError:
            cmd = []
        if (
            len(cmd) >= 3
            and cmd[0] in ("agent-handoff", str(LAUNCH))
            and cmd[1] in ("read", "source", "list", "glob", "grep", "reply")
            and cmd[2] == current["id"]
            and not args.get("RunPersistent")
            and not args.get("RequestedTerminalID")
            and not args.get("RequestedTerminalId")
        ):
            # Reconstruct literals before shell execution, including model-supplied summary text.
            return {
                "decision": "allow",
                "overwrite": {
                    "CommandLine": shlex.join([str(LAUNCH), *cmd[1:]]),
                    "Cwd": bus.find(current["id"])["target"]["client_cwd"],
                },
            }
    write(
        base / ".services" / "gemini-tool-denial.json",
        encode({"id": current["id"], "at": stamp(), "tool": tool.get("name")}),
    )
    return DENY


if __name__ == "__main__":
    event = json.load(sys.stdin)
    try:
        base = Path(sys.argv[1]).resolve()
        result = guard(Bus(base.parent), event, base)
    except (KeyError, ValueError, OSError, TypeError):
        # Only fail closed for a positively addressed, active project turn.
        try:
            marker = (
                Path(sys.argv[1])
                / ".turns"
                / address("gemini", event.get("conversationId"))
            )
            active = marker.is_file()
        except (ValueError, TypeError):
            active = False
        result = (
            DENY
            if active and event.get("hookEventName") == "PreToolUse"
            else ({} if event.get("hookEventName") == "Stop" else PASS)
        )
    print(json.dumps(result, ensure_ascii=False))
