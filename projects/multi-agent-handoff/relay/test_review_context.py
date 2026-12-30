"""Offline review context checks with synthetic text, sessions and queue."""
from contextlib import chdir
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
from uuid import uuid4

from handoff_queue import Bus
from windows import SESSION_ENV
import review_stage


class ReviewContext(TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.cwd = self.root / "project"
        self.cwd.mkdir()
        self.enterContext(chdir(self.cwd))
        self.lead = str(uuid4())
        self.enterContext(patch.dict(os.environ, {
            "HOME": str(self.root / "home"), SESSION_ENV["gemini"]: self.lead,
            "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1",
        }, clear=True))
        self.bus = Bus(self.root / "queue")
        self.bus.configure("demo", [self.cwd])
        self.windows = {name: str(uuid4()) for name in ("blackbox", "reverse")}
        for role, sid in self.windows.items():
            self.bus.bind("demo", "codex", sid, self.cwd, role)
        self.scope = dict(task="proof", stage="design", round="1")
        self.brief = dict(authorized=True, checked=True, windows=self.windows, author=str(uuid4()),
                          original="请保留最后一行。", goal="Read the full text.", idea="逐段读。",
                          instruction="PRIVATE_GUESS", candidate="Start\n正文\nEnd", version="r1",
                          limits="Read only.", review_context={"reverse": "DESIGN_ONLY",
                                                             "blackbox": "OBSERVATIONS_ONLY"})

    def step(self, action, **data):
        return review_stage.run(self.bus, action, dict(self.scope, **data))

    def cli(self, who, *args, stdin=None, ok=True):
        env = dict(os.environ)
        if who != "lead":
            env.pop(SESSION_ENV["gemini"])
            env[SESSION_ENV["codex"]] = self.windows[who]
        script = Path(__file__).resolve().with_name("relay.py")
        p = subprocess.run([sys.executable, "-B", str(script), "--root", str(self.bus.root), *args],
                           env=env, input=stdin, capture_output=True, timeout=10)
        self.assertEqual(p.returncode == 0, ok, p.stderr)
        return p.stdout

    def test_originals_isolation_and_project_followup(self):
        case = dict(id="LOCAL_ONLY", revision="1", input="End?", criterion="Keep it.")
        row = dict(source="s", quote="PRIVATE_NOTE", response="PRIVATE_REPLY", response_source="r",
                   use=dict(approved=True, question=case))
        packet = dict(self.brief, rows=[row])
        first = self.step("launch", **packet)["delivery"]
        self.assertEqual(first, self.step("launch", **packet)["delivery"])
        self.assertEqual(set(first), {"blackbox", "reverse"})
        for role, key in first.items():
            raw = self.cli(role, "read", key, "--raw")
            job = json.loads(raw)
            for field in ("original", "idea", "goal", "candidate"):
                self.assertEqual(job[field], packet[field])
            self.assertEqual(job["review_context"], packet["review_context"][role])
            for marker in (b"PRIVATE_", b"LOCAL_ONLY",
                           b"OBSERVATIONS_ONLY" if role == "reverse" else b"DESIGN_ONLY"):
                self.assertNotIn(marker, raw)
            if role == "reverse":
                self.assertNotIn("questions", job)
            else:
                self.assertEqual(len(job["questions"]), 12)
                system = job
        self.cli("reverse", "read", first["blackbox"], "--raw", ok=False)
        report = "\n".join(f"[{q['id']}] Synthetic result." for q in system["questions"])
        self.bus.reply(first["blackbox"], "codex", self.windows["blackbox"], self.cwd, "r1", body=report)
        followup = self.step("collect")["delivery"]["project"]
        project = json.loads(self.cli("blackbox", "read", followup, "--raw"))
        self.assertEqual(project["questions"], [case])
        self.assertEqual(project["review_context"], "OBSERVATIONS_ONLY")
        self.assertNotIn("DESIGN_ONLY", json.dumps(project))

    def test_reuse_changes_and_decline(self):
        ids = self.step("launch", **self.brief)["delivery"]
        with self.assertRaises(ValueError):
            self.step("launch", **dict(self.brief, review_context={"reverse": "changed"}))
        with self.assertRaises(ValueError):
            self.step("launch", **self.brief, round="2")
        self.cli("reverse", "read", ids["reverse"])
        self.cli("reverse", "reply", ids["reverse"], "--summary", "r1", "--body", "Gap.", "--decline")
        status = self.step("collect")
        self.assertIn("reverse", status["issues"])
        self.assertIn("reverse", status["missing"])
        self.assertFalse(status["recorded"])

    def test_stdin_and_character_pages(self):
        text = "  甲🟢\r\n第二段" * 53 + "终  \r\n"
        key = self.cli("lead", "send", "--to", "codex", "--to-session", self.windows["reverse"],
                       "--mode", "discuss", "--file", "-", stdin=text.encode()).decode().strip()
        self.assertEqual(self.cli("reverse", "read", key, "--raw"), text.encode() + b"\n")
        page = lambda offset: self.cli("reverse", "read", key, "--offset", str(offset), "--limit", "95")
        self.assertEqual(b"".join(page(i) for i in range(0, len(text), 95)), text.encode())
        self.assertEqual(page(len(text)), b"")
        self.cli("reverse", "reply", key, "--summary", "OK", "--file", "-",
                 "--body", "conflict", stdin=text.encode(), ok=False)
        rid = self.cli("reverse", "reply", key, "--summary", "OK", "--file", "-",
                       stdin=text.encode()).decode().strip()
        self.assertEqual(self.cli("lead", "read", rid, "--raw"),
                         ("OK\n\n" + text + "\n").encode())

    def test_project_dependencies_and_addressing(self):
        key = self.step("launch", **self.brief)["delivery"]["reverse"]
        source = self.cwd / "discussion" / "input.md"
        source.parent.mkdir()
        source.write_text("approved")
        outside = self.root / "other.md"
        outside.write_text("outside")
        alias = self.cwd / "alias"
        alias.symlink_to(outside)
        read = lambda p, **kw: self.cli("reverse", "source", key, "--path", str(p), **kw)
        self.assertEqual(read(source).strip(), b"approved")
        for blocked in (outside, alias, self.bus.find(key)["path"]):
            read(blocked, ok=False)


    def managed_reply(self, key):
        path = self.bus.base("demo") / ".turns" / self.lead
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(dict(id=key, project="demo", session=self.lead,
                                        mode="work", kind="reply")))
        os.environ["RELAY_MANAGED_TURN"] = key

    def test_rejected_return_can_send_one_correction(self):
        ids = self.step("launch", **self.brief)["delivery"]
        self.cli("reverse", "read", ids["reverse"])
        reply = self.bus.reply(ids["reverse"], "codex", self.windows["reverse"],
                               self.cwd, "wrong", body="Check the version.")
        self.assertEqual(reply["mode"], "work")
        self.managed_reply(reply["id"])
        with self.assertRaises(ValueError):
            self.step("collect")
        result = self.cli("lead", "read", reply["id"])
        self.assertIn(b"rejected_reply", result)
        fix = self.step("supplement", role="reverse", rejected_reply=reply["id"])["next_job"]
        self.assertNotEqual(fix["request"], ids["reverse"])
        self.assertIn("Correction: Use the exact version", fix["brief"])
        for _ in range(2):
            self.assertEqual(self.step("collect")["delivery"]["reverse"], fix["request"])
        self.assertEqual(self.bus.find(fix["request"])["mode"], "discuss")
        self.assertEqual(len(self.bus.snapshot(self.bus.base("demo"))), 4)
        with self.assertRaises(ValueError):
            self.step("decide")

    def test_correction_identifies_missing_findings_without_leaking_answers(self):
        ids = self.step("launch", **self.brief)["delivery"]
        sid = self.windows["blackbox"]
        job = json.loads(self.cli("blackbox", "read", ids["blackbox"], "--raw"))
        lines = [f"[{q['id']}] Checked." for q in job["questions"]]
        key = job["questions"][-1]["id"]
        partial = "\n".join(lines[:-1] + [f"[{key}]"])
        reply = self.bus.reply(ids["blackbox"], "codex", sid, self.cwd, "r1", body=partial)
        self.managed_reply(reply["id"])
        self.cli("lead", "read", reply["id"])
        fix = self.step("supplement", role="blackbox", rejected_reply=reply["id"])["next_job"]
        self.step("collect")
        job2 = json.loads(self.cli("blackbox", "read", fix["request"], "--raw"))
        self.assertEqual(job2["questions"], job["questions"])
        self.assertTrue(job2["brief"].endswith("Missing or unreadable IDs: " + key))
        self.assertNotIn("Checked.", job2["brief"])
        self.bus.reply(fix["request"], "codex", sid, self.cwd, "r1", body="\n".join(lines))
        self.assertEqual(self.step("collect")["received"], ["blackbox"])

    def test_overlapping_reports_resume_and_seal_once(self):
        ids = self.step("launch", **self.brief)["delivery"]
        def answer(role):
            job = json.loads(self.cli(role, "read", ids[role], "--raw"))
            report = "\n".join(f"[{q['id']}] Checked." for q in job.get("questions", []))
            return self.bus.reply(ids[role], "codex", self.windows[role], self.cwd,
                                  "r1", body=report or "Check assumptions.")["id"]
        first = answer("reverse")
        self.managed_reply(first)
        self.assertIn(b"Review return", self.cli("lead", "read", first))
        second = answer("blackbox")
        self.assertTrue(self.cli("lead", "read", second, "--raw").startswith(b"r1\n"))
        self.assertIn("blackbox", self.step("status")["missing"])
        self.assertIn(b"review decide", self.cli("lead", "read", second))
        self.assertEqual(len(self.step("decide")["answers"]), 2)
        self.assertTrue(self.step("finish", decision="Retest.", verification="Read.")["recorded"])
        self.assertIn(b"already recorded", self.cli("lead", "read", first))

    def test_foreground_and_dispatch_share_one_window_lock(self):
        path = self.bus.base("demo") / ".dispatch" / self.lead
        def interrupt(_):
            with self.assertRaises(BlockingIOError):
                with review_stage.lock(path, blocking=False):
                    self.fail("dispatch could interrupt the wait")
            raise InterruptedError
        with patch.object(review_stage.time, "sleep", interrupt), self.assertRaises(InterruptedError):
            self.step("launch", **self.brief, wait_seconds=2)
        with review_stage.lock(path, blocking=False), patch.object(review_stage.time, "sleep") as sleep:
            self.assertTrue(self.step("collect", wait_seconds=2)["missing"])
            sleep.assert_not_called()


if __name__ == "__main__":
    main()
