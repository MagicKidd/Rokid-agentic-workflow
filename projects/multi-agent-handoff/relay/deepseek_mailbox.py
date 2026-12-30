"""Native tool bridge. A managed turn exposes only its own message and source scopes."""

import argparse
import json
import os
from pathlib import Path
import sys

from discussion import inspect_source
from handoff_queue import Bus, DEFAULT_ROOT, load, physical
from windows import ROLES, identity

S = {"type": "string"}
I = {"type": "integer"}
B = {"type": "boolean"}
FIELDS = {
    "projects": ({"project": S}, []),
    "bind": ({"project": S, "title": S, "assignment": S, "mode": S, "model": S, "effort": S}, ["title"]),
    "send": (
        {
            "to": S,
            "project": S,
            "topic": S,
            "body": S,
            "file": S,
            "id": S,
            "round": I,
            "mode": S,
            "model": S,
            "effort": S,
            "title": S,
            "set_default": B,
            "extend_reason": S,
            "to_session": S,
            "decision": B,
        },
        ["to"],
    ),
    "inbox": ({"project": S, "unread_topic": S, "unread": B}, []),
    "read": ({"id": S, "raw": B, "offset": I, "limit": I}, ["id"]),
    "reply": (
        {"id": S, "summary": S, "artifact": S, "body": S, "file": S, "decline": B},
        ["id", "summary"],
    ),
    "status": ({"id": S}, ["id"]),
    **{
        a: ({"id": S, "path": S, "query": S, "offset": I, "limit": I}, ["id", "path"])
        for a in ("list", "glob", "grep", "source")
    },
}
SCOPED = ("read", "reply", "list", "glob", "grep", "source")


def review_return(state):
    return bool(state and state["kind"] == "reply" and state["mode"] == "work"
                and state["intent"].get("review_return"))


def tools_for(scope=None, *, coordinator=False):
    return [
        {
            "name": name,
            "description": {
                "inbox": "List pending mail. Use unread for unread work across this session or unread_topic for an exact topic. Listing never marks mail read.",
                "source": "Read a page of an authorized UTF-8 source file. Offset counts lines starting at zero.",
                "read": "Read the addressed original message and record its receipt. Page raw text with offset (zero-based characters) and limit.",
                "reply": "Submit one business reply to the message after read. Optional artifact is archived as Markdown.",
                "grep": "Search for literal text within authorized files. Returns paths and line numbers.",
            }.get(name, "Project collaboration: " + name),
            "inputSchema": {
                "type": "object",
                "properties": props,
                "required": required,
                "additionalProperties": False,
            },
        }
        for name, (props, required) in FIELDS.items()
        if scope is None or name in SCOPED or (coordinator and name == "send")
    ]


def call(bus, name, args, role, session, cwd, scope=None):
    if name not in FIELDS or (
        scope and name != "send" and (name not in SCOPED or args.get("id") != scope)
    ):
        raise ValueError("tool is outside this turn's scope")
    fields, required = FIELDS[name]
    if set(args) - fields.keys() or set(required) - args.keys():
        raise ValueError("invalid tool arguments")
    if name == "projects":
        return [
            load(bus.base(p) / "PROJECT.json")
            for p in bus.listing()
            if not args.get("project") or p == args["project"].lower()
        ]
    if name in ("bind", "send", "inbox"):
        p = bus.locate(cwd, args.get("project"))
        base = bus.base(p)
        if name == "bind":
            return bus.bind(
                p,
                role,
                session,
                cwd,
                args["title"],
                assignment=args.get("assignment"),
                mode=args.get("mode"),
                model=args.get("model"),
                effort=args.get("effort"),
            )
        if name == "inbox":
            topic = args.get("unread_topic")
            unread = args.get("unread", False)
            items = []
            for s in bus.snapshot(base):
                if s["to"] != role:
                    continue
                if (unread or topic is not None) and s["target"]["session_id"] != session:
                    continue
                if unread and s["mode"] != "work":
                    continue
                if topic is not None and s["topic"] != topic:
                    continue
                status = bus.status(s)
                pending_reply = not unread and topic is None and s["kind"] == "request"
                if status["reply_id" if pending_reply else "read"]:
                    continue
                items.append(dict(id=s["id"], topic=s["topic"], path=s["path"],
                                  sender=s["from"], wake=status["wake"]))
            return items
        turn = bus.active(role, session)
        managed = os.environ.get("RELAY_MANAGED_TURN")
        reply = None
        if turn or managed or scope:
            if (turn and turn["mode"] == "work"
                    and (not managed or managed == turn["id"])
                    and (not scope or scope == turn["id"])):
                reply = bus.read_turn_reply(turn, p, role, session)
            if not review_return(reply):
                raise ValueError("an incoming turn may only reply")
            from review_stage import matches, storage
            stages = load(storage(bus, p) / "review.json")["stages"]
            if not any("closure" in s and matches(s, session, reply) for s in stages.values()):
                raise ValueError("record the decision before an authorized follow-up")
        body = body_arg(args, load(base / "PROJECT.json"), cwd, reply, bus if reply else None)
        return bus.send(
            role,
            session,
            cwd,
            args["to"],
            body,
            project=p,
            topic=args.get("topic", "general"),
            title=args.get("title"),
            default=args.get("set_default", False),
            to_session=args.get("to_session"),
            mode=args.get("mode", "discuss"),
            model=args.get("model"),
            effort=args.get("effort"),
            round_no=args.get("round", 1),
            reason=args.get("extend_reason"),
            key=args.get("id"),
            decision=args.get("decision", False),
        )["id"]
    state = bus.find(args["id"])
    if name == "status":
        return bus.status(state)
    bus.verify_target(state, role, session, cwd)
    if name == "read":
        offset, limit = args.get("offset", 0), args.get("limit", 8000)
        if type(offset) != int or offset < 0 or type(limit) != int or limit <= 0:
            raise ValueError("invalid character page")
        body = bus.read(state["id"], role, session, cwd)
        if "offset" in args or "limit" in args:
            return body[offset:offset + limit]
        if not args.get("raw") and review_return(state):
            from review_stage import resume_report
            return resume_report(bus, state, role, session, cwd) + body
        if args.get("raw") or state["kind"] != "request":
            return body
        if len(body) > 8000:
            body = (f"【阅读提示 · 非原件】原件共 {len(body)} 字符。若显示不全，用 read 按字符续读，"
                    "offset 从 0 起，limit 指定每页字符数。\n\n" + body)
        base = bus.base(state["project"])
        roots = load(base / "PROJECT.json")["authorized_roots"]
        if state["round"] > 1:
            folder = base / "topics" / state["topic"]
            roots = [*roots, str(folder / "messages"), str(folder / "artifacts")]
        return body + "\n\n本轮可检索目录\n" + "\n".join("- " + r for r in roots)
    if name == "reply":
        info = load(bus.base(state["project"]) / "PROJECT.json")
        body = body_arg(args, info, cwd, state, bus)
        artifact = None
        if args.get("artifact"):
            path = Path(cwd) / args["artifact"]
            if path.exists():
                text = source_file(args["artifact"], info, cwd, state, bus)
            elif body and Path(args["artifact"]).name == args["artifact"]:
                text = body
            else:
                raise ValueError(
                    "supply an authorized Markdown file or a new filename with --body"
                )
            artifact = path.name, text
        return bus.reply(
            state["id"],
            role,
            session,
            cwd,
            args["summary"],
            body=body,
            artifact=artifact,
            decline=args.get("decline", False),
        )["id"]
    return inspect_source(
        bus,
        state,
        name,
        args["path"],
        args.get("query", ""),
        args.get("offset", 0),
        args.get("limit", 200),
    )


def source_file(name, info, cwd, state=None, bus=None):
    from discussion import allowed

    roots = list(map(Path, info["authorized_roots"]))
    path = Path(cwd) / name
    hidden = [bus.root] if bus else []
    if not allowed(path, roots, hidden) or not path.is_file():
        raise ValueError("file outside authorized source roots")
    return path.read_text(encoding="utf-8")


def body_arg(args, info, cwd, state=None, bus=None):
    if args.get("file") is not None:
        if args.get("body") is not None:
            raise ValueError("choose body or file")
        return source_file(args["file"], info, cwd, state, bus)
    return args.get("body")


def serve(bus, role, scope=None):
    state = bus.find(scope) if scope else None
    for line in sys.stdin:
        req = json.loads(line)
        if "id" not in req:
            continue
        method = req["method"]
        res = {"id": req["id"], "jsonrpc": "2.0"}
        if method == "initialize":
            result = {
                "protocolVersion": req["params"]["protocolVersion"],
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "four-agent-handoff", "version": "3.1"},
            }
        elif method == "tools/list":
            result = {"tools": tools_for(scope, coordinator=review_return(state))}
        elif method == "tools/call":
            try:
                addr = state["target"]["session_id"] if state else identity(role)[1]
                cwd = state["target"]["client_cwd"] if state else os.getcwd()
                if role == "deepseek" and os.environ.get("DSH_SESSION_ID"):
                    addr = identity(role)[1]
                    cwd = os.getcwd()
                effective_scope = scope
                if role == "deepseek" and not effective_scope:
                    turn = bus.active(role, addr)
                    if turn and turn["mode"] == "discuss":
                        effective_scope = turn["id"]
                value = call(
                    bus,
                    req["params"]["name"],
                    req["params"].get("arguments", {}),
                    role,
                    addr,
                    cwd,
                    effective_scope,
                )
                result = {
                    "content": [
                        {
                            "type": "text",
                            "text": (
                                value
                                if isinstance(value, str)
                                else json.dumps(value, ensure_ascii=False)
                            ),
                        }
                    ]
                }
            except (ValueError, OSError, KeyError, TypeError) as exc:
                result = {
                    "isError": True,
                    "content": [{"type": "text", "text": str(exc)}],
                }
        elif method == "ping":
            result = {}
        else:
            res["error"] = {"code": -32601, "message": "Method not found"}
            print(json.dumps(res), flush=True)
            continue
        print(json.dumps({**res, "result": result}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--scope")
    parser.add_argument("--role", choices=ROLES, default="deepseek")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--tools", action="store_true")
    args = parser.parse_args()
    if args.tools:
        state = Bus(args.root).find(args.scope) if args.scope else None
        print(json.dumps(tools_for(args.scope, coordinator=review_return(state))))
    else:
        serve(Bus(args.root), args.role, args.scope)
