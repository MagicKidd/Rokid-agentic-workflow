"""Offline handoff walkthrough with synthetic reviewers. No clients, models or workers."""
import json
import os
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
from uuid import uuid4

from handoff_queue import Bus
from windows import SESSION_ENV
import review_stage


class ReviewDemo(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        self.enterContext(chdir(root))
        self.lead = str(uuid4())
        env = {k: "" for k in SESSION_ENV.values()}
        env.update(HOME=str(root / "home"), ANTIGRAVITY_CONVERSATION_ID=self.lead,
                   RELAY_MANAGED_TURN="")
        self.enterContext(patch.dict(os.environ, env))
        self.bus = Bus(root / "mail")
        self.project = root / "work"
        self.project.mkdir()
        os.chdir(self.project)
        self.bus.configure("demo", [self.project])
        self.scope = dict(task="pickup", stage="design", round="1")
        self.record = dict(source="case-1", quote="重新排队也应该有完整的十分钟。",
                           response="复核新旧计时是否独立。", response_source="reply-1",
                           use=dict(approved=True, question=dict(
                               id="P1", revision="1", input="Leave and rejoin after two minutes.",
                               criterion="A new call must get a full ten minutes.")))

    def launch(self):
        self.windows = {r: str(uuid4()) for r in ("blackbox", "reverse")}
        for name, sid in self.windows.items():
            self.bus.bind("demo", "codex", sid, self.project, name)
        self.args = dict(authorized=True, checked=True, author=str(uuid4()),
                         original="每次叫号后保留十分钟。", goal="保留完整取餐时间。",
                         idea="每次叫号独立计时。", instruction="Check the timer lifecycle.",
                         candidate="Key timers by customer.", version="demo-1",
                         limits="Design review only.", rows=[self.record], windows=self.windows)
        return self.step("launch", **self.args)

    def step(self, action, **kwargs):
        return review_stage.run(self.bus, action, dict(self.scope, **kwargs))

    def read(self, packet, role):
        sid = self.windows["blackbox" if role == "project" else role]
        raw = self.bus.read(packet["delivery"][role], "codex", sid, self.project)
        return json.loads(raw)

    def reply(self, job, text):
        return self.bus.reply(job["request"], "codex", job["recipient"], self.project,
                              job["version"], body=text)

    def test_handoff(self):
        packet = self.launch()
        self.assertEqual(set(packet["delivery"]), {"blackbox", "reverse"})
        self.assertEqual(self.step("launch", **self.args)["delivery"], packet["delivery"])
        challenge = self.read(packet, "reverse")
        system = self.read(packet, "blackbox")
        self.assertEqual(challenge["idea"], self.args["idea"])
        self.assertNotIn("questions", challenge)
        self.assertEqual(len(system["questions"]), 12)
        self.assertNotIn("P1", [q["id"] for q in system["questions"]])
        self.reply(challenge, "A timer from an earlier visit can expire during a later visit.")
        self.assertNotIn("project", self.step("collect")["delivery"])
        self.reply(system, "\n".join(f"[{q['id']}] Fixture only. Evidence pending."
                                     for q in system["questions"]))
        follow = self.step("collect")
        self.assertEqual(follow["delivery"], self.step("collect")["delivery"])
        project = self.read(follow, "project")
        self.assertEqual(project["recipient"], system["recipient"])
        self.assertEqual([q["id"] for q in project["questions"]], ["P1"])
        with self.assertRaisesRegex(ValueError, "missing review"):
            self.step("decide")
        self.reply(project, "[P1] The first timer would leave only eight minutes.")
        self.assertFalse(self.step("collect")["missing"])
        self.assertEqual(len(self.step("decide")["answers"]), 3)
        self.step("finish", decision="Key expiry by call.", verification="Retest both visits.")
        self.assertTrue(self.step("status")["recorded"])

    def test_prose_does_not_count_as_a_missing_answer(self):
        system = self.read(self.launch(), "blackbox")
        text = "\n".join(f"[{q['id']}] Check the actual result."
                         for q in system["questions"] if q["id"] != "result")
        self.reply(system, text)
        response = self.step("collect")
        self.assertEqual(response["issues"]["blackbox"]["missing_ids"], ["result"])
        self.assertNotIn("project", response["delivery"])


if __name__ == "__main__":
    main(verbosity=2)
