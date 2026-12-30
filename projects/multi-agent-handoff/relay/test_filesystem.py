import concurrent.futures
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import uuid

from discussion import inspect_source
from claude_receipt_hook import foreground_notice, sent_by_window, wake_notice
from install_local import install_claude_hooks
from project_review_hook import guard
from handoff_queue import Bus, digest, load, lock, write
from deepseek_mailbox import call, tools_for
import relay
import room_clients
from windows import identity

HERE = Path(__file__).resolve().parent


class CollaborationTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.project = self.root / "project"
        self.work = self.root / "claude tree"
        self.refs = self.root / "visualizations"
        self.other = self.root / "system"
        for p in (self.project, self.work, self.refs, self.other):
            p.mkdir()
        self.bus = Bus(self.root / "AgentCollab")
        self.bus.configure("Demo", [self.project, self.work, self.refs])
        self.bus.configure("system", [self.other])
        self.ids = {
            r: ("session-" if r == "deepseek" else "") + str(uuid.uuid4())
            for r in ("codex", "gemini", "opus", "deepseek")
        }
        for r in ("gemini", "codex", "deepseek"):
            self.bus.bind("demo", r, self.ids[r], self.project, "原生 " + r)
        self.base = self.bus.base("demo")

    def send(self, to="gemini", **kw):
        return self.bus.send(
            "opus", self.ids["opus"], self.work, to, "请独立核对。", topic="audit", **kw
        )

    def command(self, *args, cwd=None, role="opus", sid=None):
        from windows import SESSION_ENV

        env = {k: v for k, v in os.environ.items() if k not in SESSION_ENV.values()}
        env.pop("RELAY_MANAGED_TURN", None)
        env[SESSION_ENV[role]] = sid or self.ids[role]
        return subprocess.run(
            [
                sys.executable,
                "-B",
                str(HERE / "relay.py"),
                "--root",
                str(self.bus.root),
                *args,
            ],
            cwd=cwd or self.work,
            env=env,
            capture_output=True,
            text=True,
        )

    def test_unregistered_same_project_source_sends_to_actual_default(self):
        result = self.command(
            "send", "--from", "opus", "--to", "gemini", "--body", "first"
        )
        self.assertEqual(0, result.returncode, result.stderr)
        s = self.bus.find(result.stdout.strip())
        self.assertEqual(self.ids["gemini"], s["target"]["session_id"])
        self.assertEqual(str(self.work), s["source"]["client_cwd"])
        self.assertIn("first", Path(s["path"]).read_text())
        self.assertIn("first", (self.base / "topics/general/THREAD.md").read_text())
        self.assertIn("001 gemini", (self.base / "BOARD.md").read_text())
        self.assertFalse(list(self.bus.root.rglob("*.db")))

    def test_cross_project_directory_and_uuid_rejected_without_message(self):
        fail = self.command(
            "send",
            "--from",
            "opus",
            "--to",
            "gemini",
            "--project",
            "demo",
            "--body",
            "wrong",
            cwd=self.other,
        )
        self.assertNotEqual(0, fail.returncode)
        self.assertIn("system", fail.stderr)
        self.assertFalse(self.bus.snapshot(self.base))
        self.send()
        with self.assertRaisesRegex(ValueError, "another project"):
            self.bus.bind("system", "opus", self.ids["opus"], self.other, "wrong")

    def test_no_mailbox_fallback_or_forged_from(self):
        args = ("send", "--to", "gemini", "--body", "some")
        self.assertNotEqual(0, self.command(*args, "--mailbox-only").returncode)
        self.assertNotEqual(0, self.command(*args, "--from", "codex").returncode)
        self.assertFalse(self.bus.snapshot(self.base))

    def test_bind_default_switch_keeps_frozen_origin_and_destination(self):
        first = self.send("codex")
        sid = str(uuid.uuid4())
        result = self.command(
            "bind",
            "--project",
            "Demo",
            "--title",
            "新代码窗口",
            cwd=self.project,
            role="codex",
            sid=sid,
        )
        self.assertEqual(0, result.returncode, result.stderr)
        next_one = self.send("codex")
        self.assertEqual(sid, next_one["target"]["session_id"])
        self.assertEqual("新代码窗口", next_one["target"]["title"])
        self.assertEqual(
            self.ids["codex"], self.bus.find(first["id"])["target"]["session_id"]
        )
        self.assertEqual(
            1,
            sum(
                w["is_default"]
                for w in load(self.base / "PROJECT.json")["windows"]
                if w["role"] == "codex"
            ),
        )

    def test_same_topic_parallel_followups_and_exact_retry(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            messages = list(pool.map(lambda _: self.send("codex"), range(8)))
        self.assertEqual(list(range(1, 9)), sorted(s["number"] for s in messages))
        first = messages[0]
        self.assertEqual(first, self.send("codex", key=first["id"]))
        with self.assertRaisesRegex(ValueError, "different"):
            self.send("deepseek", key=first["id"])
        self.assertEqual(8, len(self.bus.snapshot(self.base)))

    def test_foreground_opus_gets_two_line_business_summary_in_its_original_window(
        self,
    ):
        self.bus.bind("demo", "opus", self.ids["opus"], self.work, "Claude")
        request = self.send("codex")
        opus = self.ids["opus"]
        event = {
            "session_id": opus,
            "hook_event_name": "PostToolUse",
            "tool_name": "Bash",
            "tool_response": {"stdout": request["id"]},
        }
        for entry in (str(room_clients.LAUNCH), "agent-handoff"):
            event["tool_input"] = {"command": f"{entry} send --to codex --body 核对"}
            self.assertEqual(request["id"], sent_by_window(event, opus))
        self.assertIsNone(sent_by_window(event, self.ids["gemini"]))
        args = (request["id"], "codex", self.ids["codex"], self.project)
        self.bus.read(*args)
        reply = self.bus.reply(*args, "已核对两个版本。\n详见原件。")
        notice = wake_notice(self.bus, request["id"], opus, seconds=1)
        lines = notice.splitlines()
        self.assertEqual(2, len(lines))
        self.assertIn("已核对两个版本。", lines[0])
        self.assertIn(reply["path"], lines[1])
        self.assertIn(f"{room_clients.LAUNCH} read {reply['id']}", lines[1])
        self.assertIsNone(wake_notice(self.bus, request["id"], self.ids["gemini"]))
        self.bus.read(reply["id"], "opus", opus, self.work)
        self.assertIsNone(wake_notice(self.bus, request["id"], opus))

    def test_foreground_opus_stop_covers_requests_replies_and_deduplicates(self):
        opus = self.ids["opus"]
        self.bus.bind("demo", "opus", opus, self.work, "Claude")
        request = self.bus.send(
            "gemini", self.ids["gemini"], self.project, "opus", "请核对前台提醒。"
        )
        stop = {"hook_event_name": "Stop", "stop_hook_active": False}
        result = foreground_notice(self.bus, stop, opus, now=100)
        self.assertEqual("block", result["decision"])
        self.assertEqual(2, len(result["reason"].splitlines()))
        self.assertIn(f"agent-handoff read {request['id']}", result["reason"])
        self.assertIsNone(foreground_notice(self.bus, stop, opus, now=101))

        second = self.bus.send(
            "gemini", self.ids["gemini"], self.project, "opus", "第二条前台提醒。"
        )
        self.assertIsNone(
            foreground_notice(
                self.bus, {**stop, "stop_hook_active": True}, opus, now=102
            )
        )
        self.assertIn(
            second["id"],
            foreground_notice(self.bus, stop, opus, now=103)["reason"],
        )

        outbound = self.send("codex")
        args = outbound["id"], "codex", self.ids["codex"], self.project
        self.bus.read(*args)
        reply = self.bus.reply(*args, "代码核对完成。")
        self.assertIn(
            reply["id"],
            foreground_notice(self.bus, stop, opus, now=104)["reason"],
        )

    def test_claude_hook_uses_stdin_session_without_environment(self):
        home = self.root / "hook-home"
        bus = Bus(home / "Documents/AgentCollab")
        bus.configure("Demo", [self.project])
        opus = str(uuid.uuid4())
        bus.bind("demo", "opus", opus, self.project, "Claude")
        bus.bind("demo", "gemini", self.ids["gemini"], self.project, "Gemini")
        request = bus.send(
            "gemini", self.ids["gemini"], self.project, "opus", "stdin 会话提醒。"
        )
        event = {
            "session_id": opus,
            "hook_event_name": "Stop",
            "stop_hook_active": False,
        }
        env = dict(os.environ)
        env["HOME"] = str(home)
        env.pop("CLAUDE_CODE_SESSION_ID", None)
        env.pop("RELAY_MANAGED_TURN", None)
        mismatch_env = {**env, "CLAUDE_CODE_SESSION_ID": str(uuid.uuid4())}
        mismatch = subprocess.run(
            [sys.executable, "-B", str(HERE / "claude_receipt_hook.py")],
            input=json.dumps(event),
            env=mismatch_env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(0, mismatch.returncode, mismatch.stderr)
        self.assertEqual("", mismatch.stdout)
        result = subprocess.run(
            [sys.executable, "-B", str(HERE / "claude_receipt_hook.py")],
            input=json.dumps(event),
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(0, result.returncode, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual("block", output["decision"])
        self.assertIn(request["id"], output["reason"])

    def test_foreground_opus_post_tool_scan_is_throttled_and_unregistered_is_silent(
        self,
    ):
        opus = self.ids["opus"]
        event = {"hook_event_name": "PostToolUse", "tool_name": "Read"}
        self.assertIsNone(foreground_notice(self.bus, event, opus, now=100))
        self.assertFalse((self.bus.root / ".services/claude-foreground").exists())

        self.bus.bind("demo", "opus", opus, self.work, "Claude")
        first = self.bus.send(
            "gemini", self.ids["gemini"], self.project, "opus", "第一条轮询提醒。"
        )
        self.assertIn(
            first["id"],
            foreground_notice(self.bus, event, opus, now=100)["hookSpecificOutput"][
                "additionalContext"
            ],
        )
        second = self.bus.send(
            "gemini", self.ids["gemini"], self.project, "opus", "第二条轮询提醒。"
        )
        self.assertIsNone(foreground_notice(self.bus, event, opus, now=159))
        self.assertIn(
            second["id"],
            foreground_notice(self.bus, event, opus, now=160)["hookSpecificOutput"][
                "additionalContext"
            ],
        )

    def test_claude_hook_install_preserves_unmanaged_settings_and_is_idempotent(self):
        custom = {
            "matcher": "Write",
            "hooks": [{"type": "command", "command": "/keep", "args": ["custom"]}],
        }
        settings = {
            "permissions": {"allow": ["Keep"]},
            "modelSettings": {"model": "opus"},
            "hooks": {"PostToolUse": [custom], "Stop": [custom]},
        }
        runtime = self.root / "runtime"
        first = install_claude_hooks(
            settings, runtime, self.root / "agent-handoff", "/test/python"
        )
        second = install_claude_hooks(
            first, runtime, self.root / "agent-handoff", "/test/python"
        )
        self.assertEqual(first, second)
        self.assertEqual({"model": "opus"}, first["modelSettings"])
        self.assertIn(custom, first["hooks"]["PostToolUse"])
        self.assertIn(custom, first["hooks"]["Stop"])
        managed = [
            hook
            for blocks in first["hooks"].values()
            for block in blocks
            for hook in block.get("hooks", [])
            if "claude_receipt_hook.py" in " ".join(map(str, hook.get("args", [])))
        ]
        self.assertEqual(5, len(managed))

    def test_round_and_request_budget(self):
        with self.assertRaisesRegex(ValueError, "budget"):
            self.send(round_no=4)
        self.send(round_no=4, reason="项目负责人 请求追加一轮")
        for i in range(23):
            self.send()
        with self.assertRaisesRegex(ValueError, "budget"):
            self.send()

    def test_p2p_read_reply_artifact_and_original_window(self):
        s = self.send("codex")
        args = (s["id"], "codex", self.ids["codex"], self.project)
        with self.assertRaisesRegex(ValueError, "read"):
            self.bus.reply(*args, "结论")
        with self.assertRaisesRegex(ValueError, "another project window"):
            self.bus.read(s["id"], "codex", str(uuid.uuid4()), self.project)
        source = self.bus.read(*args)
        self.assertIn("独立", source)
        report = ("review.md", "# 核对\n通过")
        reply = self.bus.reply(*args, "通过", artifact=report)
        self.assertEqual(reply, self.bus.reply(*args, "通过", artifact=report))
        self.assertEqual(s["source"]["session_id"], reply["target"]["session_id"])
        self.assertEqual(digest(report[1]), reply["artifact"]["sha256"])
        self.assertTrue(self.bus.status(reply)["artifact_verified"])
        self.assertTrue(self.bus.status(s)["read"])
        self.assertEqual(reply["id"], self.bus.status(s)["reply_id"])
        with self.assertRaises(ValueError):
            self.bus.reply(*args, "更改已封存的答复")
        with self.assertRaises(ValueError):
            self.bus.reply(*args, "a" * 501)
        Path(reply["artifact"]["path"]).write_text("changed")
        self.assertFalse(self.bus.status(reply)["artifact_verified"])
        self.assertNotIn("001 codex", (self.base / "BOARD.md").read_text())

    def test_summary_only_decline_and_no_reply_to_a_reply(self):
        s = self.send("deepseek")
        self.bus.read(s["id"], "deepseek", self.ids["deepseek"], self.project)
        r = self.bus.reply(
            s["id"], "deepseek", self.ids["deepseek"], self.project, "需要确认", decline=True
        )
        self.assertIsNone(r["artifact"])
        self.assertTrue(r["declined"])
        self.bus.read(r["id"], "opus", self.ids["opus"], self.work)
        with self.assertRaises(ValueError):
            self.bus.reply(r["id"], "opus", self.ids["opus"], self.work, "再次发送")

    def test_crash_replays_unfinished_file_transaction(self):
        real_write = write

        def crash(path, *args, **kw):
            if path.name == "001.json":
                raise OSError("injected crash")
            real_write(path, *args, **kw)

        with patch("handoff_queue.write", side_effect=crash), self.assertRaises(
            OSError
        ):
            self.send()
        restored = Bus(self.bus.root)
        rows = restored.snapshot(self.base)
        self.assertEqual(1, len(rows))
        self.assertIn("独立", (self.base / "topics/audit/THREAD.md").read_text())
        self.assertFalse((self.base / ".pending.json").exists())

    def test_preexisting_artifact_and_corrupt_original_leave_no_reply(self):
        s = self.send("codex")
        args = s["id"], "codex", self.ids["codex"], self.project
        self.bus.read(*args)
        path = self.base / "topics/audit/artifacts/002-review.md"
        path.parent.mkdir()
        path.write_text("third party")
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.bus.reply(*args, "yes", artifact=("review.md", "my text"))
        self.assertIsNone(self.bus.status(s)["reply_id"])
        self.assertEqual("third party", path.read_text())
        Path(s["path"]).write_text("changed")
        with self.assertRaisesRegex(ValueError, "changed"):
            self.bus.reply(*args, "yes")

    def test_changed_original_isolated_to_topic_and_unrelated_send_recovers(self):
        altered = self.send()
        Path(altered["path"]).write_text(
            Path(altered["path"]).read_text(encoding="utf-8") + "\n",
            encoding="utf-8",
        )

        healthy = self.bus.send(
            "opus",
            self.ids["opus"],
            self.work,
            "gemini",
            "另一个议题继续发送。",
            topic="healthy",
        )

        self.assertEqual("healthy", healthy["topic"])
        self.assertFalse((self.base / ".pending.json").exists())
        self.assertIn("原件已变化", (self.base / "topics/audit/THREAD.md").read_text())
        self.assertIn("原件已变化", (self.base / "BOARD.md").read_text())
        self.assertIn(
            "另一个议题继续发送",
            (self.base / "topics/healthy/THREAD.md").read_text(),
        )
        with self.assertRaisesRegex(ValueError, "message digest mismatch"):
            self.bus.read(altered["id"], "gemini", self.ids["gemini"], self.project)

    def test_assignment_preserves_delivery_and_remains_addressable(self):
        import contextlib
        import io
        from windows import window
        sid = str(uuid.uuid4())
        argv = ["--root", str(self.bus.root), "new-window", "--project", self.base.name,
                "--role", "codex", "--client-cwd", str(self.project), "--title", "implementation",
                "--assignment", "fit-1"]
        with patch.object(relay, "new_window", return_value=sid), patch.object(
            Path, "cwd", return_value=self.project
        ), contextlib.redirect_stdout(io.StringIO()):
            relay.main(argv)
        info = load(self.base / "PROJECT.json")
        self.assertEqual(window(info, "codex")["session_id"], self.ids["codex"])
        self.assertFalse(window(info, "codex", sid)["is_default"])
        self.assertEqual(window(info, "codex", sid)["assignment"], "fit-1")
        self.assertEqual(self.send("codex", to_session=sid)["target"]["session_id"], sid)
        self.assertEqual(self.send("codex")["target"]["session_id"], self.ids["codex"])

    def test_first_targeted_registration_keeps_default_empty(self):
        from windows import window
        sid = str(uuid.uuid4())
        for _ in range(2):
            call(self.bus, "bind", dict(title="worker", assignment="fit-2"),
                 "opus", sid, self.work)
        self.bus.send("opus", sid, self.work, "gemini", "ready", topic="fit-2")
        info = load(self.base / "PROJECT.json")
        self.assertEqual(sum(w["session_id"] == sid for w in info["windows"]), 1)
        self.assertFalse(window(info, "opus", sid)["is_default"])
        with self.assertRaises(ValueError):
            window(info, "opus")
        with self.assertRaises(ValueError):
            call(self.bus, "bind", dict(title="invalid", assignment="../wrong"),
                 "opus", sid, self.work)
        self.assertEqual(info, load(self.base / "PROJECT.json"))

    def test_unread_topic_is_local_and_non_consuming(self):
        sid = self.ids["gemini"]
        other = str(uuid.uuid4())
        self.bus.bind(self.base.name, "gemini", other, self.project, "other")
        first = self.send(to_session=sid)
        self.bus.read(first["id"], "gemini", sid, self.project)
        self.send(to_session=other)
        self.bus.send("opus", self.ids["opus"], self.work, "gemini",
                      "separate", topic="elsewhere", to_session=sid)
        update = self.send(to_session=sid)

        def pending(**args):
            return [x["id"] for x in call(self.bus, "inbox", args, "gemini", sid, self.project)]

        self.assertIn(first["id"], pending())
        self.assertEqual([update["id"]], pending(unread_topic="audit"))
        self.assertFalse(self.bus.status(update)["read"])
        self.assertEqual([], pending(unread_topic=""))
        with self.assertRaises(ValueError):
            call(self.bus, "inbox", {"unread_topic": "audit"}, "gemini", sid,
                 self.project, scope=first["id"])
        self.bus.read(update["id"], "gemini", sid, self.project)
        self.assertEqual([], pending(unread_topic="audit"))
        self.assertIn(update["id"], pending())

    def test_long_reply_survives_delivery_and_retry(self):
        for size in (500, 501, 18437):
            with self.subTest(size=size):
                req = self.send("codex")
                args = req["id"], "codex", self.ids["codex"], self.project
                self.bus.read(*args)
                summary = "审" * (size - 1) + "✓"
                body = "Evidence\n" * 2050 + "End."
                reply = self.bus.reply(*args, summary, body=body)
                self.assertEqual(summary, self.bus.find(reply["id"])["summary"])
                self.assertEqual(summary + "\n\n" + body, self.bus.read(
                    reply["id"], "opus", self.ids["opus"], self.work))
                notice = room_clients.notice(reply)
                self.assertIn(summary[:100], notice)
                self.assertNotIn(summary[:101], notice)
                self.assertEqual(reply["id"], self.bus.reply(*args, summary, body=body)["id"])
                with self.assertRaises(ValueError):
                    self.bus.reply(*args, summary[:-1] + "!", body=body)

    def test_reply_still_requires_meaningful_summary(self):
        req = self.send("codex")
        args = req["id"], "codex", self.ids["codex"], self.project
        self.bus.read(*args)
        for value in (None, 1, "", "  \n "):
            with self.assertRaises(ValueError):
                self.bus.reply(*args, value, body="Evidence")
        self.assertIsNone(self.bus.status(req)["reply_id"])

    def test_long_window_title_keeps_identity_and_printable_check(self):
        args = self.base.name, "codex", self.ids["codex"], self.project
        title = "Review " + "核" * 180
        entry = self.bus.bind(*args, title)
        self.assertEqual(title, entry["title"])
        self.assertEqual(self.ids["codex"], entry["session_id"])
        for bad in ("  ", "line\nbreak", "control\x00"):
            with self.assertRaises(ValueError):
                self.bus.bind(*args, bad)

    def test_duplicate_reply_summary_and_body_are_written_once(self):
        request = self.send("codex")
        args = request["id"], "codex", self.ids["codex"], self.project
        self.bus.read(*args)

        reply = self.bus.reply(*args, "通过", body="  通过  ")

        payload = Path(reply["path"]).read_text().split("\n---\n", 1)[1].strip()
        self.assertEqual("通过", payload)

    def test_search_past_64k_multi_root_and_project_boundaries(self):
        s = self.send("deepseek")
        (self.refs / "big.md").write_text("a" * 70000 + "\nneedle\n")
        discussion = self.project / "discussion"
        discussion.mkdir()
        (discussion / "r1.md").write_text("needle blind")
        (self.project / "alias").symlink_to(self.other)
        (self.other / "secret").write_text("needle")
        read = lambda a, p, **kw: inspect_source(self.bus, s, a, str(p), **kw)
        self.assertIn("big.md", read("list", self.refs))
        self.assertIn("big.md", read("glob", self.refs, query="*.md"))
        self.assertIn(":2:", read("grep", self.refs, query="needle"))
        self.assertEqual("needle\n", read("source", self.refs / "big.md", offset=1))
        self.assertEqual("needle blind", read("source", discussion / "r1.md"))
        self.assertEqual(f"{discussion / 'r1.md'}:1: needle blind", read("grep", self.project, query="needle"))
        for path in (
            self.project / "alias/secret",
            self.other / "secret",
            Path(s["path"]),
        ):
            with self.assertRaises(ValueError):
                read("source", path)

    def test_scoped_mcp_rejects_send_injection_and_other_messages(self):
        s = self.send("deepseek")
        other = self.send("deepseek")
        for name, args in (
            ("send", {"to": "opus", "body": "forward"}),
            ("read", {"id": other["id"]}),
        ):
            with self.assertRaises(ValueError):
                call(
                    self.bus,
                    name,
                    args,
                    "deepseek",
                    self.ids["deepseek"],
                    self.project,
                    s["id"],
                )
        messages = [
            {"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {"name": "read", "arguments": {"id": s["id"]}},
            },
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "reply",
                    "arguments": {"id": s["id"], "summary": "ok"},
                },
            },
        ]
        r = subprocess.run(
            [
                sys.executable,
                str(HERE / "deepseek_mailbox.py"),
                "--root",
                str(self.bus.root),
                "--scope",
                s["id"],
                "--role",
                "deepseek",
            ],
            input="".join(json.dumps(m) + "\n" for m in messages),
            capture_output=True,
            text=True,
            check=True,
        )
        listing, receipt, business = map(json.loads, r.stdout.splitlines())
        self.assertNotIn("send", [t["name"] for t in listing["result"]["tools"]])
        self.assertNotIn("isError", receipt["result"])
        self.assertNotIn("isError", business["result"])
        self.assertEqual(3, len(self.bus.snapshot(self.base)))

    def test_managed_discuss_disables_external_tools_work_keeps_client_rules(self):
        self.bus.bind("demo", "opus", self.ids["opus"], self.work, "Claude")
        for role in ("opus", "codex", "deepseek"):
            s = self.bus.send("gemini", self.ids["gemini"], self.project, role, "check")
            with patch.object(
                room_clients, "claude_binary", return_value="/test/claude"
            ), patch.object(room_clients, "dsh_cmd", return_value=["dsh"]):
                a, notice = room_clients.command(s, self.bus)
                b, _ = room_clients.command({**s, "mode": "work"}, self.bus)
            self.assertEqual(2, len(notice.splitlines()))
            self.assertIn(s["path"], notice)
            if role == "opus":
                self.assertIn("--strict-mcp-config", a)
                self.assertNotIn("--tools", b)
            if role == "codex":
                self.assertIn(
                    'mcp_servers.relay.default_tools_approval_mode="approve"', a
                )
                self.assertIn("--ignore-user-config", a)
                self.assertNotIn("--ignore-user-config", b)

    def test_opus_discuss_keeps_the_strict_read_only_tool_fence(self):
        self.bus.bind("demo", "opus", self.ids["opus"], self.work, "Claude")
        state = self.bus.send(
            "gemini", self.ids["gemini"], self.project, "opus", "review"
        )
        with patch.object(room_clients, "claude_binary", return_value="/test/claude"):
            argv, _ = room_clients.command(state, self.bus)
        self.assertEqual(
            ["mcp__relay__*"],
            argv[argv.index("--allowedTools") + 1 : argv.index("--tools")],
        )
        self.assertEqual("", argv[argv.index("--tools") + 1])
        self.assertIn("--strict-mcp-config", argv)
        self.assertEqual("", argv[argv.index("--setting-sources") + 1])
        self.assertEqual("dontAsk", argv[argv.index("--permission-mode") + 1])
        for forbidden in (
            "acceptEdits",
            "Edit",
            "Write",
            "Bash(git status*)",
            "--permission-prompts",
            "--disallowedTools",
            "--add-dir",
        ):
            self.assertNotIn(forbidden, argv)

    def test_opus_work_gets_only_approved_development_tools_and_project_roots(self):
        self.bus.bind("demo", "opus", self.ids["opus"], self.work, "Claude")
        state = self.bus.send(
            "gemini", self.ids["gemini"], self.project, "opus", "implement",
            mode="work",
        )
        with patch.object(room_clients, "claude_binary", return_value="/test/claude"):
            argv, _ = room_clients.command(state, self.bus)
        self.assertEqual("acceptEdits", argv[argv.index("--permission-mode") + 1])
        self.assertEqual("none", argv[argv.index("--permission-prompts") + 1])
        allowed = [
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
        ]
        self.assertEqual(
            allowed,
            argv[argv.index("--allowedTools") + 1 : argv.index("--disallowedTools")],
        )
        denied = [
            "Bash(git push*)",
            "Bash(git reset --hard*)",
            "Bash(git clean*)",
            "Bash(rm -rf*)",
            "Bash(adb *)",
            "Bash(launchctl *)",
        ]
        self.assertEqual(
            denied,
            argv[
                argv.index("--disallowedTools") + 1 : argv.index("--permission-mode")
            ],
        )
        add_dirs = [
            argv[index + 1]
            for index, value in enumerate(argv)
            if value == "--add-dir"
        ]
        self.assertEqual([str(self.project), str(self.refs)], add_dirs)
        self.assertNotIn(str(self.work), add_dirs)

    def test_isolation_after_worker_exit_releases_next_and_does_not_replay(self):
        s = self.send("codex")
        follow = self.send("codex")
        self.bus.event(s, "uncertain", reason="provider interrupted")
        with lock(self.base / ".dispatch" / self.ids["codex"]), self.assertRaises(
            BlockingIOError
        ):
            relay.isolate(self.bus, s)
        relay.isolate(self.bus, s)
        with patch.object(
            relay, "command", return_value=(["/test"], "notice")
        ), patch.object(
            relay.subprocess,
            "run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ), patch.object(
            relay, "delivered", return_value=True
        ):
            relay.dispatch(self.bus, s)
            relay.dispatch(self.bus, follow)
            relay.dispatch(self.bus, follow)
        self.assertEqual("isolated", self.bus.status(s)["wake"])
        self.assertEqual(
            ["dispatching", "sent"], [e["kind"] for e in self.bus.events(follow)]
        )

    def test_read_after_uncertain_wake_releases_next_without_replaying(self):
        original = self.send("codex")
        follow = self.send("codex")
        self.bus.event(original, "uncertain", reason="native receipt unavailable")
        with patch.object(
            relay, "command", return_value=(["/test"], "notice")
        ) as command, patch.object(
            relay.subprocess,
            "run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ), patch.object(
            relay, "delivered", return_value=True
        ):
            relay.dispatch(self.bus, follow)
            command.assert_not_called()
            self.bus.read(original["id"], "codex", self.ids["codex"], self.project)
            relay.dispatch(self.bus, original)
            relay.dispatch(self.bus, follow)
            command.assert_called_once_with(follow, self.bus)
        self.assertEqual("uncertain", self.bus.status(original)["wake"])
        self.assertEqual("sent", self.bus.status(follow)["wake"])

    def test_codex_discuss_busy_uses_bounded_backoff_without_event_growth(self):
        busy = self.send("codex")
        permanent = self.send("codex")
        active_writer = subprocess.CompletedProcess(
            [], 1, "", "RPC error -32600: thread already has an active writer"
        )
        accepted = subprocess.CompletedProcess([], 0, "receipt", "")
        cycle = subprocess.CompletedProcess(
            [], 1, "", "invalid paginated history lineage: cycle detected"
        )
        when = datetime.now(timezone.utc)
        with patch.object(
            relay, "command", return_value=(["/test"], "notice")
        ), patch.object(
            relay.subprocess, "check_output", return_value=""
        ), patch.object(
            relay.subprocess,
            "run",
            side_effect=[active_writer] * 5 + [accepted, cycle],
        ), patch.object(
            relay, "delivered", return_value=True
        ), patch.object(
            relay, "datetime", wraps=datetime
        ) as clock, patch(
            "builtins.print"
        ) as report:
            clock.now.return_value = when
            relay.dispatch(self.bus, busy)
            self.assertEqual("queued", self.bus.status(busy)["wake"])
            self.assertEqual(
                ["dispatching"],
                [event["kind"] for event in self.bus.events(busy)],
            )
            self.assertEqual(1, self.bus.status(busy)["retry"]["attempt"])
            self.assertEqual(
                when.timestamp() + 10,
                self.bus.status(busy)["retry"]["retry_after"],
            )
            self.assertIn(
                "桌面窗占位待前台收件", (self.base / "BOARD.md").read_text()
            )
            self.assertFalse((self.base / ".turns" / self.ids["codex"]).exists())

            relay.dispatch(self.bus, busy)
            self.assertEqual("queued", self.bus.status(busy)["wake"])
            self.assertEqual(1, len(self.bus.events(busy)))
            for seconds, attempt, delay in (
                (10, 2, 30),
                (40, 3, 60),
                (100, 4, 300),
                (400, 5, 300),
            ):
                clock.now.return_value = when + timedelta(seconds=seconds)
                relay.dispatch(self.bus, busy)
                retry = self.bus.status(busy)["retry"]
                self.assertEqual(attempt, retry["attempt"])
                self.assertEqual(when.timestamp() + seconds + delay, retry["retry_after"])
                self.assertEqual(1, len(self.bus.events(busy)))
            clock.now.return_value = when + timedelta(seconds=700)
            relay.dispatch(self.bus, busy)
            self.assertEqual("sent", self.bus.status(busy)["wake"])
            self.assertIsNone(self.bus.status(busy)["retry"])
            self.assertEqual(
                ["dispatching", "sent"],
                [event["kind"] for event in self.bus.events(busy)],
            )
            self.assertNotIn(
                "桌面窗占位待前台收件", (self.base / "BOARD.md").read_text()
            )

            relay.dispatch(self.bus, permanent)

        self.assertEqual("uncertain", self.bus.status(permanent)["wake"])
        self.assertEqual(1, report.call_count)
        self.assertIn("cycle detected", report.call_args.args[0])

    def test_window_unread_work_across_topics(self):
        sid = self.ids["codex"]
        other = str(uuid.uuid4())
        self.bus.bind(self.base.name, "codex", other, self.project, "other")
        self.send("codex", to_session=other, mode="work")
        self.send("codex", to_session=sid, mode="discuss")
        first = self.send("codex", to_session=sid, mode="work")
        second = self.bus.send("opus", self.ids["opus"], self.work, "codex",
                               "update", topic="revision", to_session=sid, mode="work")
        def unread():
            result = self.command("inbox", "--unread", role="codex", sid=sid, cwd=self.project)
            self.assertEqual(0, result.returncode, result.stderr)
            return {s["id"] for s in json.loads(result.stdout)}
        self.assertEqual({first["id"], second["id"]}, unread())
        self.assertFalse(self.bus.status(second)["read"])
        self.bus.read(second["id"], "codex", sid, self.project)
        self.assertEqual({first["id"]}, unread())

    def test_busy_reply_is_pulled_or_wakes_on_idle_once(self):
        sid = self.ids["codex"]
        for when in ("during", "after", "idle"):
            with self.subTest(when=when):
                req = self.bus.send("codex", sid, self.project, "gemini",
                                    "check", topic=when, mode="work")
                self.bus.read(req["id"], "gemini", self.ids["gemini"], self.project)
                item = self.bus.reply(req["id"], "gemini", self.ids["gemini"], self.project, "result")
                self.assertFalse(room_clients.codex_queue_eligible(item))
                def read():
                    self.bus.read(item["id"], "codex", sid, self.project)
                def busy(*args, **kwargs):
                    if when == "during":
                        read()
                    return subprocess.CompletedProcess([], 1, "", "already has an active writer")
                with patch.object(relay, "command", return_value=(["resume"], "")), \
                        patch.object(relay.subprocess, "check_output", return_value=""), \
                        patch.object(room_clients, "codex_rpc", return_value={"data": []}), \
                        patch.object(relay.subprocess, "run", side_effect=busy) as native:
                    relay.dispatch(self.bus, item)
                    if when != "during":
                        self.assertEqual("queued", self.bus.status(item)["wake"])
                        self.assertTrue(self.bus.status(item)["retry"])
                    if when == "after":
                        read()
                    if when == "idle":
                        self.bus.set_retry(item, **{**self.bus.retry(item), "retry_after": 0})
                        native.side_effect = None
                        native.return_value = subprocess.CompletedProcess([], 0, "\n".join([
                            json.dumps(dict(type="thread.started", thread_id=sid)),
                            json.dumps(dict(type="turn.completed"))]), "")
                        relay.dispatch(self.bus, item)
                        self.assertEqual("sent", self.bus.status(item)["wake"])
                        read()
                    relay.dispatch(self.bus, item)
                    self.assertEqual(2 if when == "idle" else 1, native.call_count)
                    self.assertIsNone(self.bus.retry(item))
                    kinds = [e["kind"] for e in self.bus.events(item)]
                    self.assertEqual(1, kinds.count("read"))
                    self.assertNotIn("desktop_queued", kinds)

    def test_connected_idle_window_accepts_only_confirmed_wakes(self):
        item = self.send("codex", mode="work")
        desktop = self.root / "desktop"
        desktop.touch()
        desktop.chmod(0o700)
        with patch.object(room_clients, "CODEX_DESKTOP", desktop), \
                patch.object(room_clients, "codex_rpc") as probe:
            for msg in ({**item, "kind": "reply"}, {**item, "remind": True}):
                for status in ("inProgress", "interrupted", "failed", "completed"):
                    probe.return_value = {"data": [{"status": status, "completedAt": None}]}
                    self.assertIsNone(room_clients.codex_queue_command(msg))
                probe.return_value = {"data": [{"status": "completed", "completedAt": 123}]}
                self.assertIsNotNone(room_clients.codex_queue_command(msg))
                self.assertIsNone(room_clients.codex_queue_command({**msg, "mode": "discuss"}))
            probe.side_effect = ValueError("unavailable")
            self.assertIsNone(room_clients.codex_queue_command(msg))

    def test_work_pulled_during_busy_probe_skips_desktop(self):
        item = self.send("codex", mode="work", decision=True)
        def busy(*args, **kwargs):
            self.bus.read(item["id"], "codex", self.ids["codex"], self.project)
            return subprocess.CompletedProcess([], 1, "", "already has an active writer")
        with patch.object(relay, "command", return_value=(["resume"], "")), \
                patch.object(relay.subprocess, "check_output", return_value=""), \
                patch.object(relay.subprocess, "run", side_effect=busy) as native:
            relay.dispatch(self.bus, item)
            self.assertEqual(1, native.call_count)
            self.assertEqual("fetched", self.bus.status(item)["wake"])

    def test_codex_work_busy_falls_back_to_native_desktop_queue(self):
        work = self.send("codex", mode="work")
        active_writer = subprocess.CompletedProcess(
            [], 1, "", "RPC error -32600: thread already has an active writer"
        )
        queued_id = str(uuid.uuid4())
        queued = subprocess.CompletedProcess(
            [],
            0,
            f"Queued message {queued_id} for thread {self.ids['codex']}.\n",
            "",
        )
        queue_argv = ["/desktop/codex", "queue", "--thread", self.ids["codex"]]
        with patch.object(
            relay, "command", return_value=(["/resume"], "managed notice")
        ), patch.object(
            relay, "codex_queue_command", return_value=(queue_argv, None)
        ) as queue_command, patch.object(
            relay.subprocess, "check_output", return_value=""
        ), patch.object(
            relay.subprocess, "run", side_effect=[active_writer, queued]
        ) as native:
            relay.dispatch(self.bus, work)
        queue_command.assert_called_once_with(work)
        self.assertEqual(queue_argv, native.call_args_list[1].args[0])
        self.assertIsNone(native.call_args_list[1].kwargs["input"])
        self.assertEqual("sent", self.bus.status(work)["wake"])
        self.assertEqual(
            ["dispatching", "desktop_queued", "sent"],
            [event["kind"] for event in self.bus.events(work)],
        )
        queue_event = self.bus.events(work)[1]
        self.assertEqual(queued_id, queue_event["queue_id"])
        self.assertEqual(self.ids["codex"], queue_event["session"])
        self.assertIn("native desktop queue accepted", self.bus.events(work)[-1]["reason"])

    def test_codex_queue_without_matching_receipt_is_not_retried(self):
        active_writer = subprocess.CompletedProcess(
            [], 1, "", "RPC error -32600: thread already has an active writer"
        )
        for result in (
            subprocess.CompletedProcess([], 0, "", ""),
            subprocess.CompletedProcess(
                [], 0, f"Queued message {uuid.uuid4()} for thread {uuid.uuid4()}.", ""
            ),
            subprocess.CompletedProcess([], 1, "", "queue unavailable"),
            subprocess.TimeoutExpired("codex queue", 20),
        ):
            with self.subTest(result=result):
                session = str(uuid.uuid4())
                self.bus.bind(self.base.name, "codex", session, self.project, "队列测试", default=False)
                work = self.send("codex", mode="work", to_session=session)
                queue_argv = ["/desktop/codex", "queue", "--thread", session]
                with (
                    patch.object(relay, "command", return_value=(["/resume"], "notice")),
                    patch.object(relay, "codex_queue_command", return_value=(queue_argv, None)),
                    patch.object(relay.subprocess, "check_output", return_value=""),
                    patch.object(relay.subprocess, "run", side_effect=[active_writer, result] * 2) as native,
                    patch.object(relay, "datetime", wraps=datetime) as clock,
                ):
                    now = datetime.now(timezone.utc)
                    clock.now.return_value = now
                    relay.dispatch(self.bus, work)
                    clock.now.return_value = now + timedelta(hours=1)
                    relay.dispatch(self.bus, work)
                    self.assertEqual(2, native.call_count)
                status = self.bus.status(work)
                self.assertEqual("uncertain", status["wake"])
                self.assertIsNone(status["retry"])
                self.assertEqual(["dispatching", "uncertain"], [e["kind"] for e in status["events"]])

    def test_codex_legacy_unacknowledged_queue_is_not_replayed(self):
        work = self.send("codex", mode="work")
        self.bus.event(work, "dispatching")
        self.bus.set_retry(
            work, phase="retry", attempt=1, retry_after=0,
            reason="native Codex session is busy and desktop queue receipt is unavailable (exit 0)",
        )
        with (
            patch.object(relay, "command", return_value=(["/resume"], "notice")),
            patch.object(relay.subprocess, "check_output", return_value=""),
            patch.object(
                relay.subprocess, "run", return_value=subprocess.CompletedProcess([], 1, "", "")
            ) as native,
        ):
            relay.dispatch(self.bus, work)
            native.assert_not_called()
        status = self.bus.status(work)
        self.assertEqual("uncertain", status["wake"])
        self.assertIsNone(status["retry"])

    def test_confirmed_read_recovers_before_earlier_sorted_followup(self):
        sid = self.ids["codex"]
        old = self.bus.send(
            "opus", self.ids["opus"], self.work, "codex", "first", topic="z-old", mode="work"
        )
        self.bus.event(old, "dispatching")
        self.bus.read(old["id"], "codex", sid, self.project)
        follow = self.send("codex", mode="work")
        with (
            patch.object(relay, "command", return_value=(["/resume"], "notice")),
            patch.object(relay.subprocess, "check_output", return_value=""),
            patch.object(relay.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "", "")) as native,
            patch.object(relay, "delivered", return_value=True),
        ):
            with lock(self.base / ".dispatch" / sid):
                relay.work(self.bus, "codex", once=True)
                self.assertEqual("dispatching", self.bus.status(old)["wake"])
                native.assert_not_called()
            relay.work(self.bus, "codex", once=True)
            self.assertEqual("fetched", self.bus.status(old)["wake"])
            self.assertEqual("sent", self.bus.status(follow)["wake"])
            native.assert_called_once()

    def test_interrupted_unread_still_waits_for_the_original(self):
        old = self.send("codex", mode="work")
        self.bus.event(old, "dispatching")
        follow = self.send("codex", mode="work")
        with patch.object(relay, "command") as native:
            relay.work(self.bus, "codex", once=True)
            self.assertEqual("uncertain", self.bus.status(old)["wake"])
            self.assertEqual("queued", self.bus.status(follow)["wake"])
            native.assert_not_called()

    def test_idle_reload_request_targets_only_the_running_worker(self):
        from install_local import request_idle_reload

        folder = self.bus.root / ".services"
        request = folder / "codex.reload"
        self.assertFalse(request_idle_reload(self.bus.root, "codex"))
        relay.work(self.bus, "codex", once=True)
        self.assertFalse(request_idle_reload(self.bus.root, "codex"))
        self.assertFalse(request.exists())

        def request_update():
            self.assertTrue(request_idle_reload(self.bus.root, "codex"))
            self.assertEqual(load(folder / "codex.json")["started"], request.read_text())
            return {}

        request.write_text("previous-worker")
        with (
            patch.object(self.bus, "listing", side_effect=request_update) as listing,
            patch.object(relay.time, "sleep"),
        ):
            relay.work(self.bus, "codex")
            listing.assert_called_once()
        self.assertFalse(request.exists())

    def test_early_read_releases_next_delivery_after_native_return(self):
        first = self.send("codex", mode="work")
        follow = self.send("codex", mode="work")
        delivered = []

        def receive(s, *args, **kwargs):
            delivered.append(s["id"])
            if s is first:
                self.bus.read(s["id"], "codex", self.ids["codex"], self.project)
                self.assertEqual("dispatching", self.bus.status(s)["wake"])
            return True

        with (
            patch.object(relay, "command", return_value=(["/resume"], "notice")),
            patch.object(relay.subprocess, "check_output", return_value=""),
            patch.object(relay.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "", "")),
            patch.object(relay, "delivered", side_effect=receive),
        ):
            relay.dispatch(self.bus, first)
            relay.dispatch(self.bus, follow)
        self.assertEqual([first["id"], follow["id"]], delivered)
        self.assertEqual("fetched", self.bus.status(first)["wake"])
        self.assertEqual("sent", self.bus.status(follow)["wake"])

    def test_codex_retrying_discuss_does_not_head_of_line_block_work_queue(self):
        discuss = self.send("codex", mode="discuss")
        work = self.send("codex", mode="work")
        desktop = self.root / "codex-desktop"
        desktop.touch()
        desktop.chmod(0o700)
        active_writer = subprocess.CompletedProcess(
            [], 1, "", "RPC error -32600: thread already has an active writer"
        )
        queued_id = str(uuid.uuid4())
        queued = subprocess.CompletedProcess(
            [],
            0,
            f"Queued message {queued_id} for thread {self.ids['codex']}.\n",
            "",
        )
        when = datetime.now(timezone.utc)
        with patch.object(room_clients, "CODEX_DESKTOP", desktop), patch.object(
            relay, "command", return_value=(["/resume"], "managed notice")
        ), patch.object(
            relay.subprocess, "check_output", return_value=""
        ), patch.object(
            relay.subprocess,
            "run",
            side_effect=[active_writer, active_writer, queued],
        ) as native, patch.object(
            relay, "datetime", wraps=datetime
        ) as clock:
            clock.now.return_value = when
            relay.dispatch(self.bus, discuss)
            self.assertEqual("queued", self.bus.status(discuss)["wake"])
            self.assertEqual(1, self.bus.status(discuss)["retry"]["attempt"])

            clock.now.return_value = when + timedelta(seconds=1)
            relay.dispatch(self.bus, work)

        self.assertEqual("sent", self.bus.status(work)["wake"])
        self.assertIn(
            "native desktop queue accepted", self.bus.events(work)[-1]["reason"]
        )
        self.assertEqual(str(desktop), native.call_args_list[2].args[0][0])
        self.assertEqual("queue", native.call_args_list[2].args[0][1])
        self.assertEqual("queued", self.bus.status(discuss)["wake"])
        self.assertEqual(1, self.bus.status(discuss)["retry"]["attempt"])

    def test_codex_retrying_peer_still_blocks_same_capability_and_uncertain_blocks_work(
        self,
    ):
        discuss_first = self.send("codex", mode="discuss")
        discuss_second = self.send("codex", mode="discuss")
        work_first = self.send("codex", mode="work")
        work_second = self.send("codex", mode="work")
        desktop = self.root / "codex-desktop"
        desktop.touch()
        desktop.chmod(0o700)
        active_writer = subprocess.CompletedProcess(
            [], 1, "", "RPC error -32600: thread already has an active writer"
        )
        when = datetime.now(timezone.utc)
        with patch.object(room_clients, "CODEX_DESKTOP", desktop), patch.object(
            relay, "command", return_value=(["/resume"], "managed notice")
        ), patch.object(
            relay.subprocess, "check_output", return_value=""
        ), patch.object(
            relay.subprocess,
            "run",
            side_effect=[active_writer, active_writer],
        ) as native, patch.object(
            relay, "datetime", wraps=datetime
        ) as clock:
            clock.now.return_value = when
            relay.dispatch(self.bus, discuss_first)
            clock.now.return_value = when + timedelta(seconds=1)
            relay.dispatch(self.bus, discuss_second)
            self.assertEqual(1, native.call_count)
            self.assertEqual("queued", self.bus.status(discuss_second)["wake"])
            self.assertIsNone(self.bus.status(discuss_second)["retry"])

            # Native work queue is unavailable, so this work has not been submitted.
            with patch.object(relay, "codex_queue_command", return_value=None):
                relay.dispatch(self.bus, work_first)
            self.assertEqual(2, native.call_count)
            self.assertEqual("queued", self.bus.status(work_first)["wake"])
            self.assertEqual(1, self.bus.status(work_first)["retry"]["attempt"])
            relay.dispatch(self.bus, work_second)
            self.assertEqual(2, native.call_count)
            self.assertEqual("queued", self.bus.status(work_second)["wake"])

            # Clear work_first retry and mark discuss_first uncertain: work_second must stay blocked.
            self.bus.clear_retry(work_first)
            self.bus.clear_retry(discuss_first)
            self.bus.event(discuss_first, "uncertain", reason="provider interrupted")
            relay.dispatch(self.bus, work_second)
            self.assertEqual(2, native.call_count)
            self.assertEqual("queued", self.bus.status(work_second)["wake"])

    def test_all_codex_desktop_windows_use_desktop_runtime_and_work_queue(self):
        default = self.send("codex")
        desktop = self.root / "codex-desktop"
        desktop.touch()
        desktop.chmod(0o700)
        with patch.object(room_clients, "CODEX_DESKTOP", desktop):
            argv, _ = room_clients.command(default, self.bus)
            self.assertEqual(str(desktop), argv[0])
            separate = {**default, "target": {**default["target"], "is_default": False}}
            argv, _ = room_clients.command(separate, self.bus)
            self.assertEqual(str(desktop), argv[0])
            work = {**separate, "mode": "work"}
            queue, _ = room_clients.codex_queue_command(work)
            self.assertEqual(str(desktop), queue[0])
            self.assertIsNone(
                room_clients.codex_queue_command({**separate, "mode": "discuss"})
            )

    def test_claude_busy_reuses_one_agents_probe_within_ttl(self):
        session = self.ids["opus"]
        listing = subprocess.CompletedProcess(
            [], 0, json.dumps([{"sessionId": session}]), ""
        )
        room_clients._CLAUDE_BUSY_CACHE.clear()
        with patch.object(
            room_clients, "claude_binary", return_value="/claude"
        ), patch.object(room_clients.subprocess, "run", return_value=listing) as native:
            self.assertTrue(room_clients.claude_busy(session, now=100, ttl=12))
            self.assertTrue(room_clients.claude_busy(session, now=111, ttl=12))
            self.assertTrue(room_clients.claude_busy(session, now=112, ttl=12))
        self.assertEqual(2, native.call_count)

    def test_worker_skips_broken_messages_and_scans_other_projects(self):
        altered = self.send("deepseek")
        Path(altered["path"]).write_text("tampered")
        broken = self.bus.send(
            "opus", self.ids["opus"], self.work, "deepseek", "invalid state", topic="broken"
        )
        Path(broken["state_path"]).write_text("{")
        healthy = self.bus.send(
            "opus", self.ids["opus"], self.work, "deepseek", "healthy", topic="healthy"
        )
        remote = "session-" + str(uuid.uuid4())
        self.bus.bind("system", "deepseek", remote, self.other, "Other")
        another = self.bus.send(
            "opus", str(uuid.uuid4()), self.other, "deepseek", "other project", topic="ok"
        )

        def command(state, bus):
            return ["/native"], room_clients.notice(state)

        with patch.object(relay, "command", side_effect=command), patch.object(
            relay.subprocess,
            "run",
            return_value=subprocess.CompletedProcess([], 0, "", ""),
        ) as native, patch.object(relay, "delivered", return_value=True):
            relay.work(self.bus, "deepseek", once=True)
        self.assertEqual(2, native.call_count)
        self.assertEqual("queued", self.bus.status(altered)["wake"])
        self.assertEqual("sent", self.bus.status(healthy)["wake"])
        self.assertEqual("sent", self.bus.status(another)["wake"])
        self.assertTrue((self.base / "topics/broken/RECOVERY.md").is_file())
        self.assertEqual("{", Path(broken["state_path"]).read_text())

    def test_r2_can_review_this_topics_messages_but_not_states_or_other_topics(self):
        first = self.send("codex")
        r2 = self.send("codex", round_no=2)
        result = inspect_source(self.bus, r2, "source", first["path"])
        self.assertIn("请独立核对", result)
        with self.assertRaises(ValueError):
            inspect_source(self.bus, r2, "source", first["state_path"])
        with self.assertRaises(ValueError):
            inspect_source(self.bus, first, "source", r2["path"])

    def test_c0_ordinary_windows_and_missing_id_pass_to_native_policy(self):
        hook_path = self.work / ".agents/hooks.json"
        hook_path.parent.mkdir()
        hook_path.write_text('{"other-project-hook":{}}')
        room_clients.ensure_project_hook(self.work, self.base)
        self.assertEqual(
            set(json.loads(hook_path.read_text())),
            {"other-project-hook", "four-agent-handoff"},
        )
        for event in (
            {"conversationId": self.ids["gemini"]},
            {"conversationId": str(uuid.uuid4())},
            {},
        ):
            for name in ("read_file", "run_command", "edit_file"):
                self.assertEqual(
                    {"decision": "allow"},
                    guard(
                        self.bus,
                        {
                            **event,
                            "hookEventName": "PreToolUse",
                            "toolCall": {"name": name},
                        },
                        self.base,
                    ),
                )

    def test_corrupt_topic_preserves_transcript_on_new_posts(self):
        s = self.send()
        topic = Path(s["path"]).parent.parent
        old = (topic / "THREAD.md").read_bytes()
        (topic / "RECOVERY.md").write_text("preserve")
        Path(s["state_path"]).unlink()
        self.bus.send(
            "opus", self.ids["opus"], self.work, "gemini", "new topic", topic="new"
        )
        self.assertEqual(old, (topic / "THREAD.md").read_bytes())
        with self.assertRaisesRegex(ValueError, "isolated"):
            self.send()

    def test_gemini_guard_and_completion(self):
        s = self.send()
        session = self.ids["gemini"]
        active = self.base / ".turns" / session
        write(
            active, json.dumps({"id": s["id"], "mode": "discuss", "project": "demo"})
        )
        event = {
            "conversationId": session,
            "hookEventName": "PreToolUse",
            "toolCall": {"name": "run_command", "args": {"CommandLine": "ls /"}},
        }
        self.assertEqual("deny", guard(self.bus, event)["decision"])
        event["toolCall"]["args"]["CommandLine"] = "agent-handoff read " + s["id"]
        self.assertEqual("allow", guard(self.bus, event)["decision"])
        guard(
            self.bus,
            {"conversationId": session, "hookEventName": "Stop", "fullyIdle": True},
        )
        self.assertFalse(active.exists())

    def test_project_review_hook_uses_custom_root(self):
        request = self.send()
        session = self.ids["gemini"]
        write(
            self.base / ".turns" / session,
            json.dumps({"id": request["id"], "mode": "discuss", "project": "demo"}),
        )
        event = {
            "conversationId": session,
            "hookEventName": "PreToolUse",
            "toolCall": {
                "name": "run_command",
                "args": {"CommandLine": "agent-handoff read " + request["id"]},
            },
        }

        result = subprocess.run(
            [sys.executable, str(HERE / "project_review_hook.py"), str(self.base)],
            input=json.dumps(event),
            capture_output=True,
            text=True,
            check=True,
        )

        decision = json.loads(result.stdout)
        self.assertEqual("allow", decision["decision"])
        self.assertEqual(str(self.project), decision["overwrite"]["Cwd"])

    def test_native_create_requires_valid_cwd_and_freezes_title(self):
        with patch.object(
            relay, "new_window", return_value=str(uuid.uuid4())
        ) as create, patch.object(Path, "cwd", return_value=self.project):
            relay.main(
                [
                    "--root",
                    str(self.bus.root),
                    "new-window",
                    "--project",
                    "demo",
                    "--role",
                    "codex",
                    "--client-cwd",
                    str(self.project),
                    "--title",
                    "评审",
                ]
            )
            create.assert_called_once_with("codex", self.project, "评审")
        self.assertEqual("评审", self.send("codex")["target"]["title"])

    def test_gemini_dispatch_accepts_any_matching_project_for_cwd(self):
        fake_home = self.root / "fake-home"
        projects_dir = fake_home / ".gemini/config/projects"
        projects_dir.mkdir(parents=True)
        for pid in ("proj-main", "proj-pilot"):
            write(
                projects_dir / f"{pid}.json",
                json.dumps(
                    {
                        "id": pid,
                        "projectResources": {
                            "resources": [
                                {"gitFolder": {"folderUri": self.project.as_uri()}}
                            ]
                        },
                    }
                ),
            )
        request = self.send("gemini")
        with patch.object(Path, "home", return_value=fake_home):
            self.assertEqual(
                ["proj-main", "proj-pilot"],
                room_clients.gemini_projects(self.project),
            )
            with patch.object(
                relay,
                "gemini_api",
                return_value={
                    "metadata": {"projectId": "proj-pilot"},
                    "state": {"runState": "RUN_STATE_RUNNING"},
                },
            ):
                relay.dispatch(self.bus, request)
            with patch.object(
                relay,
                "gemini_api",
                return_value={
                    "metadata": {"projectId": "proj-other"},
                    "state": {"runState": "RUN_STATE_IDLE"},
                },
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    "native Antigravity project differs from frozen destination",
                ):
                    relay.dispatch(self.bus, request)
