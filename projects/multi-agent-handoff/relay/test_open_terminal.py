#!/usr/bin/env python3
"""Unit tests for relay/open_terminal.py security, path containment, quoting, and single-driver gates."""

import fcntl
import json
import os
from pathlib import Path
from unittest.mock import patch
import re
import stat
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import open_terminal as ot


class OpenTerminalTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = Path(self.td.name) / "AgentCollab"
        self.proj_dir = Path(self.td.name) / "work" / "proj-a"
        self.outside_dir = Path(self.td.name) / "outside"
        self.proj_dir.mkdir(parents=True)
        self.outside_dir.mkdir(parents=True)

        self.collab = self.root / "demo"
        (self.collab / "topics/t1/state").mkdir(parents=True)
        (self.collab / ".turns").mkdir(parents=True)
        (self.collab / ".dispatch").mkdir(parents=True)

        self.valid_codex_id = "11111111-aaaa-4111-8111-111111111111"
        self.valid_opus_id = "22222222-bbbb-4222-8222-222222222222"
        self.outside_id = "11111111-2222-3333-4444-555555555555"
        self.gemini_id = "22222222-3333-4444-5555-666666666666"

        pjson = {
            "project": "demo",
            "collab_dir": str(self.collab),
            "authorized_roots": [str(self.proj_dir)],
            "windows": [
                {
                    "role": "codex",
                    "session_id": self.valid_codex_id,
                    "client_cwd": str(self.proj_dir),
                    "title": "恶意标题 $(touch /tmp/pwned); `id`\x1b]0;bad\x07",
                },
                {
                    "role": "opus",
                    "session_id": self.valid_opus_id,
                    "client_cwd": str(self.proj_dir),
                    "title": "示例项目 · 阶段实现（Claude）",
                },
                {
                    "role": "codex",
                    "session_id": self.outside_id,
                    "client_cwd": str(self.outside_dir),
                    "title": "Escaped root",
                },
                {
                    "role": "gemini",
                    "session_id": self.gemini_id,
                    "client_cwd": str(self.proj_dir),
                    "title": "Gemini native",
                },
            ],
        }
        (self.collab / "PROJECT.json").write_text(json.dumps(pjson), encoding="utf-8")

    def tearDown(self):
        self.td.cleanup()

    def install_fixture(self):
        from contextlib import redirect_stdout
        from io import StringIO

        import install_local as installer
        from handoff_queue import Bus

        account = Path(self.td.name) / "test-account"
        bus_root = account / "Documents/AgentCollab"
        with (
            patch.object(installer, "ACCOUNT", account),
            patch.object(installer, "DEFAULT_ROOT", bus_root),
            patch.object(installer, "gemini_project", return_value=self.gemini_id),
            patch.object(Bus, "listing", return_value={}),
            patch.dict(os.environ, {"ANTIGRAVITY_PROJECT_DIR": str(self.proj_dir)}),
            redirect_stdout(StringIO()),
        ):
            installer.install(reload=False)
        return account

    def test_rejects_malformed_session_and_project(self):
        for bad_sid in ["abc;rm -rf /", "../etc/passwd", "$(whoami)", "short", "a b c d e f"]:
            with self.assertRaises(ValueError):
                ot.validate_session_id(bad_sid)
        for bad_proj in ["../escape", "proj;id", ""]:
            with self.assertRaises(ValueError):
                ot.validate_project_name(bad_proj)

    def test_rejects_outside_authorized_root_and_symlink_escape(self):
        with self.assertRaisesRegex(ValueError, "outside authorized_roots"):
            ot.resolve_window(self.root, "demo", self.outside_id)

        # Symlink inside authorized root pointing outside must also be rejected via realpath
        sym = self.proj_dir / "escape-link"
        sym.symlink_to(self.outside_dir)
        pj_path = self.collab / "PROJECT.json"
        data = json.loads(pj_path.read_text(encoding="utf-8"))
        data["windows"].append(
            {
                "role": "codex",
                "session_id": "33333333-4444-5555-6666-777777777777",
                "client_cwd": str(sym),
                "title": "symlink escape",
            }
        )
        pj_path.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "outside authorized_roots"):
            ot.resolve_window(self.root, "demo", "33333333-4444-5555-6666-777777777777")

    def test_rejects_non_cli_role(self):
        with self.assertRaisesRegex(ValueError, "does not use a CLI Terminal window"):
            ot.resolve_window(self.root, "demo", self.gemini_id)

    def test_sanitizes_control_chars_and_never_executes_title_in_script(self):
        info = ot.resolve_window(self.root, "demo", self.valid_codex_id)
        self.assertNotIn("\x1b", info["title"])
        self.assertNotIn("\x07", info["title"])

        # Launcher script must NOT contain raw title text at all, must be 0700 outside project tree
        script = ot.create_temp_command_script(
            ["/usr/bin/true", "--session", self.valid_codex_id], cwd=info["client_cwd"]
        )
        try:
            mode = stat.S_IMODE(script.stat().st_mode)
            self.assertEqual(mode, 0o700)
            self.assertNotEqual(os.path.commonpath([str(self.proj_dir), str(script)]), str(self.proj_dir))
            body = script.read_text(encoding="utf-8")
            self.assertIn('rm -f -- "$0"', body)
            self.assertNotIn("pwned", body)
            # Executing the script must succeed and self-delete
            subprocess.run(["/bin/sh", str(script)], check=True)
            self.assertFalse(script.exists())
        finally:
            script.unlink(missing_ok=True)

    def test_single_driver_gate_detects_bus_dispatching_and_lock_and_process(self):
        # Clean idle first
        self.assertEqual(
            ot.session_busy_reasons(
                self.collab, "codex", self.valid_codex_id, ps_lines_fn=lambda: [], claude_sessions_fn=set
            ),
            [],
        )

        # 1. Active bus dispatching event
        st_path = self.collab / "topics/t1/state/001.json"
        st_path.write_text(
            json.dumps({"id": "msg-1", "kind": "request", "target": {"session_id": self.valid_codex_id}}),
            encoding="utf-8",
        )
        ev_dir = self.collab / "topics/t1/state/001.events"
        ev_dir.mkdir()
        (ev_dir / "000001-dispatching.json").write_text(json.dumps({"kind": "dispatching"}), encoding="utf-8")
        reasons = ot.session_busy_reasons(
            self.collab, "codex", self.valid_codex_id, ps_lines_fn=lambda: [], claude_sessions_fn=set
        )
        self.assertIn("bus_dispatching:msg-1", reasons)

        # Once replied, bus state clears
        (ev_dir / "000002-replied.json").write_text(json.dumps({"kind": "replied"}), encoding="utf-8")
        self.assertEqual(
            ot.session_busy_reasons(
                self.collab, "codex", self.valid_codex_id, ps_lines_fn=lambda: [], claude_sessions_fn=set
            ),
            [],
        )

        # 2. flock lock held on .turns/<session_id>
        turn_lock = self.collab / ".turns" / self.valid_codex_id
        turn_lock.write_text("", encoding="utf-8")
        with open(turn_lock, "r+") as fh:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                reasons = ot.session_busy_reasons(
                    self.collab, "codex", self.valid_codex_id, ps_lines_fn=lambda: [], claude_sessions_fn=set
                )
                self.assertIn("turn_lock_held", reasons)
            finally:
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)

        # 3. Active codex process (both direct `resume <id>` and `resume --no-daemon <id>`)
        for sample_cmd in (
            f"/fixture/.local/bin/codex exec resume {self.valid_codex_id}",
            f"/fixture/.local/bin/codex resume --no-daemon {self.valid_codex_id}",
        ):
            reasons = ot.session_busy_reasons(
                self.collab,
                "codex",
                self.valid_codex_id,
                ps_lines_fn=lambda c=sample_cmd: [c],
                claude_sessions_fn=set,
            )
            self.assertIn("codex_process_active", reasons)

        # Verify resume_argv uses --no-daemon for codex and source/runtime open_terminal.py stay byte-identical
        import hashlib

        # This test exercises argv construction even on hosts without a native client.
        binary = self.proj_dir / "codex"
        with patch.object(ot, "CODEX_BIN", binary):
            with self.assertRaisesRegex(ValueError, "Codex CLI binary is unavailable"):
                ot.resume_argv("codex", self.valid_codex_id)
            binary.touch()
            codex_argv = ot.resume_argv("codex", self.valid_codex_id)
            self.assertEqual(codex_argv[0], str(binary))
        self.assertEqual(codex_argv[1:], ["resume", "--no-daemon", self.valid_codex_id])
        src_ot = Path(__file__).resolve().parent / "open_terminal.py"
        rt_ot = self.install_fixture() / ".local/share/four-agent-handoff/open_terminal.py"
        self.assertTrue(rt_ot.is_file())
        self.assertEqual(
            hashlib.sha256(src_ot.read_bytes()).hexdigest(),
            hashlib.sha256(rt_ot.read_bytes()).hexdigest(),
        )

        # 4. Active opus via claude agents
        reasons = ot.session_busy_reasons(
            self.collab,
            "opus",
            self.valid_opus_id,
            ps_lines_fn=lambda: [],
            claude_sessions_fn=lambda: {self.valid_opus_id},
        )
        self.assertIn("claude_agent_busy", reasons)

    def test_resume_mode_blocks_when_busy_and_watch_mode_succeeds_dry_run(self):
        st_path = self.collab / "topics/t1/state/002.json"
        st_path.write_text(
            json.dumps({"id": "msg-2", "kind": "request", "target": {"session_id": self.valid_codex_id}}),
            encoding="utf-8",
        )
        ev_dir = self.collab / "topics/t1/state/002.events"
        ev_dir.mkdir()
        (ev_dir / "000001-dispatching.json").write_text(json.dumps({"kind": "dispatching"}), encoding="utf-8")

        with self.assertRaisesRegex(RuntimeError, "session_busy"):
            ot.open_terminal(self.root, "demo", self.valid_codex_id, mode="resume", dry_run=True)

        # watch mode MUST still succeed cleanly with zero lock contention
        res = ot.open_terminal(self.root, "demo", self.valid_codex_id, mode="watch", dry_run=True)
        self.assertEqual(res["mode"], "watch")
        self.assertFalse(res["launched"])
        self.assertIn("--attach-loop", res["argv"])
        self.assertIn("bus_dispatching:msg-2", res["busy_reasons"])

    def test_acquire_driver_locks_mutual_exclusion_and_symlink_rejection(self):
        # Holding driver locks blocks a second concurrent acquire (matches relay.py flock semantics)
        with ot.acquire_driver_locks(self.collab, self.valid_codex_id):
            with self.assertRaisesRegex(RuntimeError, "session_busy"):
                with ot.acquire_driver_locks(self.collab, self.valid_codex_id):
                    pass
        # After release, re-acquire succeeds cleanly
        with ot.acquire_driver_locks(self.collab, self.valid_codex_id):
            pass

        # Symlink in .turns must be rejected
        sym_lock = self.collab / ".turns" / self.valid_opus_id
        sym_lock.symlink_to(self.outside_dir / "fake")
        with self.assertRaisesRegex(RuntimeError, "symlink"):
            with ot.acquire_driver_locks(self.collab, self.valid_opus_id):
                pass

    def test_cli_rejects_root_argument_no_spoofing(self):
        # Production main() must reject --root completely so callers cannot spoof PROJECT.json
        with self.assertRaises(SystemExit) as cm:
            ot.main(["--root", str(self.root), "--project", "demo", "--session", self.valid_codex_id, "--dry-run"])
        self.assertNotEqual(cm.exception.code, 0)

    def test_rejects_project_dir_and_project_json_symlinks(self):
        # Project directory symlink pointing outside canonical root must be rejected
        evil_collab = self.outside_dir / "evil-proj"
        evil_collab.mkdir()
        (evil_collab / "PROJECT.json").write_text(
            (self.collab / "PROJECT.json").read_text(encoding="utf-8"), encoding="utf-8"
        )
        (self.root / "evil-link").symlink_to(evil_collab)
        with self.assertRaisesRegex(ValueError, "symlink|escapes"):
            ot.resolve_window(self.root, "evil-link", self.valid_codex_id)

        # Symlink PROJECT.json inside a real project dir must also be rejected
        proj_b = self.root / "proj-b"
        proj_b.mkdir()
        (proj_b / "PROJECT.json").symlink_to(evil_collab / "PROJECT.json")
        with self.assertRaisesRegex(ValueError, "symlink"):
            ot.resolve_window(self.root, "proj-b", self.valid_codex_id)

    @staticmethod
    def _find_forbidden_raw_resume_commands(md_text: str) -> list[str]:
        """Detect any executable raw codex resume / claude --resume command in Markdown text/code.

        Allows explanatory prohibition prose referencing bare tool names (e.g., '严禁绕过该入口下发裸 `codex resume`'),
        but rejects any fenced code block containing raw resume, any command with session args/chaining/prompts,
        or any bare inline resume outside an explicit prohibition clause.
        """
        raw_pat = re.compile(r"(?:^|[\s`'\"$;&|])(codex\s+resume|claude\s+--resume)(?:\s+\S+)?", re.I)
        arg_pat = re.compile(r"(codex\s+resume|claude\s+--resume)\s+[^\s`\"'）】)]+", re.I)
        prohibit_pat = re.compile(r"(严禁|禁止|不得|禁绕过|不许)")

        hits: list[str] = []
        in_fence = False
        for lineno, line in enumerate(md_text.splitlines(), 1):
            if line.strip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                if raw_pat.search(line) and "agent-handoff-terminal" not in line:
                    hits.append(f"L{lineno} (fenced): {line.strip()}")
                continue
            # Outside fenced blocks: any raw resume WITH an argument/session token is ALWAYS forbidden
            if arg_pat.search(line):
                hits.append(f"L{lineno} (command-with-arg): {line.strip()}")
                continue
            # Even bare `codex resume` / `claude --resume` without args is forbidden unless on an explicit prohibition clause
            if raw_pat.search(line) and "agent-handoff-terminal" not in line:
                # Check the local clause containing the match
                clauses = re.split(r"[。；\n]", line)
                for clause in clauses:
                    if raw_pat.search(clause) and not prohibit_pat.search(clause):
                        hits.append(f"L{lineno} (non-prohibition): {clause.strip()}")
        return hits

    def test_raw_resume_detector_rejects_negative_fixtures(self):
        neg_cases = [
            "手动兜底：`codex resume 11111111-aaaa-4111-8111-111111111111`",
            "手动兜底：claude --resume 22222222-bbbb-4222-8222-222222222222",
            "```bash\ncd /tmp && claude --resume 22222222-bbbb-4222-8222-222222222222\n```",
            "```sh\n$ codex resume <session_id>\n```",
            "受阻时请执行 `codex resume` 或 `claude --resume` 接管。",
        ]
        for sample in neg_cases:
            hits = self._find_forbidden_raw_resume_commands(sample)
            self.assertTrue(hits, f"Detector failed to catch forbidden raw resume sample: {sample!r}")

    def test_skill_has_no_raw_resume_fallback_command(self):
        # Must FAIL if SKILL.md is missing (never silently skip)
        skill_path = Path(__file__).resolve().parent / "skill/SKILL.md"
        self.assertTrue(skill_path.is_file(), f"Missing packaged SKILL.md at {skill_path}")
        txt = skill_path.read_text(encoding="utf-8")
        self.assertIn("agent-handoff-terminal", txt)
        self.assertIn("严禁绕过该入口下发裸", txt)
        hits = self._find_forbidden_raw_resume_commands(txt)
        self.assertEqual(hits, [], f"Forbidden raw resume commands found in SKILL.md: {hits}")

    def test_installed_rules_and_skill_parity_and_invariants(self):
        import hashlib

        home = self.install_fixture()
        relay_skill = Path(__file__).resolve().parent / "skill/SKILL.md"
        skill_paths = [
            relay_skill,
            home / ".gemini/config/skills/four-agent-handoff/SKILL.md",
            home / ".codex/skills/four-agent-handoff/SKILL.md",
            home / ".claude/skills/four-agent-handoff/SKILL.md",
            home / ".dsh/skills/four-agent-handoff/SKILL.md",
        ]
        skill_hashes = set()
        for sp in skill_paths:
            self.assertTrue(sp.is_file(), f"Missing SKILL.md: {sp}")
            txt = sp.read_text(encoding="utf-8")
            skill_hashes.add(hashlib.sha256(txt.encode("utf-8")).hexdigest())
            self.assertIn("agent-handoff-terminal", txt)
            self.assertIn("严禁绕过该入口下发裸", txt)
            self.assertIn("Codex 优先使用桌面端窗口", txt)
            self.assertIn("Codex 桌面窗路由注意", txt)
            self.assertIn("codex queue", txt)
            self.assertIn("deepseek 作为实习学员", txt)
            self.assertIn("Codex（codex）严格独立审核", txt)
            self.assertEqual(
                self._find_forbidden_raw_resume_commands(txt),
                [],
                f"Forbidden raw resume command found in {sp}",
            )
        self.assertEqual(len(skill_hashes), 1, "5 SKILL.md copies must be byte-identical")

        shared_rules = relay_skill.parent.parent.parent / "rules/team.md"
        block = shared_rules.read_text(encoding="utf-8")
        for clause in (
            "DeepSeek Harness 仅在项目负责人明确指定时承接", "产出须经 Codex 独立审核",
            "Codex 优先使用桌面端窗口", "Codex 承担复杂设计、主线实现和修复",
            "Claude 聚焦关键节点的独立复审与架构把关",
            "review launch", "review collect", "执行指令使用英文",
        ):
            self.assertIn(clause, block)

        handoff_paths = [
            home / ".gemini/config/rules/four-agent-handoff.md",
            home / ".codex/AGENTS.md",
            home / ".claude/CLAUDE.md",
            home / ".dsh/AGENTS.md",
        ]
        for hp in handoff_paths:
            txt = hp.read_text(encoding="utf-8")
            m = re.search(r"<!-- four-agent-handoff:begin -->\n(.*?)\n<!-- four-agent-handoff:end -->", txt, re.S)
            self.assertIsNotNone(m, f"Missing four-agent-handoff block in {hp}")
            hb = m.group(1)
            self.assertIn("Codex 优先使用桌面端窗口", hb)
            self.assertIn("deepseek 作为实习学员", hb)
            self.assertIn("Codex严格审核", hb)

    def test_room_clients_model_defaults_and_runtime_parity(self):
        import hashlib
        import io
        import relay
        import room_clients as rc
        from handoff_queue import Bus
        from unittest.mock import patch

        self.assertEqual(rc.CODEX_MODEL_ARGS, ("-m", "gpt-5-codex", "-c", 'model_reasoning_effort="xhigh"'))
        self.assertEqual(rc.OPUS_MODEL_ARGS, ("--model", "opus", "--effort", "medium"))

        # All updated relay runtime modules must stay byte-identical between source and installed runtime
        runtime = self.install_fixture() / ".local/share/four-agent-handoff"
        for fname in ("windows.py", "handoff_queue.py", "deepseek_mailbox.py", "room_clients.py", "relay.py", "open_terminal.py"):
            src_p = Path(__file__).resolve().parent / fname
            rt_p = runtime / fname
            self.assertTrue(rt_p.is_file(), f"Missing runtime file: {rt_p}")
            self.assertEqual(
                hashlib.sha256(src_p.read_bytes()).hexdigest(),
                hashlib.sha256(rt_p.read_bytes()).hexdigest(),
                f"Source/runtime mismatch for {fname}",
            )

        # Verify command() respects defaults, per-target custom model/effort, and live PROJECT.json fallback
        bus_root = Path(self.td.name).resolve() / "ModelBus"
        bus = Bus(bus_root)
        bus.configure("model-demo", [self.proj_dir.resolve()])
        msg_file = bus_root / "model-demo/topics/t1/msg.md"
        msg_file.parent.mkdir(parents=True, exist_ok=True)
        msg_body = "---\nid: m-opus\n---\n\n请核验模型与思考强度参数。\n"
        msg_file.write_text(msg_body, encoding="utf-8")
        msg_sha = hashlib.sha256(msg_body.encode("utf-8")).hexdigest()

        with patch.object(rc, "claude_binary", return_value="/fake/claude"):
            for mode in ("discuss", "work"):
                s_opus = {
                    "id": "m-opus",
                    "kind": "request",
                    "project": "model-demo",
                    "topic": "t1",
                    "number": 1,
                    "from": "gemini",
                    "to": "opus",
                    "mode": mode,
                    "path": str(msg_file),
                    "sha256": msg_sha,
                    "target": {
                        "role": "opus",
                        "session_id": self.valid_opus_id,
                        "client_cwd": str(self.proj_dir.resolve()),
                        "title": "Test Opus",
                    },
                }
                argv_opus, _ = rc.command(s_opus, bus)
                self.assertEqual(argv_opus[argv_opus.index("--model") + 1], "opus")
                self.assertEqual(argv_opus[argv_opus.index("--effort") + 1], "medium")

                s_opus_custom = {
                    **s_opus,
                    "target": {**s_opus["target"], "model": "opus", "effort": "high"},
                }
                argv_opus_c, _ = rc.command(s_opus_custom, bus)
                self.assertEqual(argv_opus_c[argv_opus_c.index("--model") + 1], "opus")
                self.assertEqual(argv_opus_c[argv_opus_c.index("--effort") + 1], "high")

                s_codex = {
                    **s_opus,
                    "id": "m-codex",
                    "to": "codex",
                    "target": {
                        "role": "codex",
                        "session_id": self.valid_codex_id,
                        "client_cwd": str(self.proj_dir.resolve()),
                        "title": "Test Codex",
                    },
                }
                argv_codex, _ = rc.command(s_codex, bus)
                self.assertEqual(argv_codex[argv_codex.index("-m") + 1], "gpt-5-codex")
                self.assertIn('model_reasoning_effort="xhigh"', argv_codex)

                s_codex_custom = {
                    **s_codex,
                    "target": {**s_codex["target"], "model": "codex-model-example", "effort": "high"},
                }
                argv_codex_c, _ = rc.command(s_codex_custom, bus)
                self.assertEqual(argv_codex_c[argv_codex_c.index("-m") + 1], "codex-model-example")
                self.assertIn('model_reasoning_effort="high"', argv_codex_c)

            # Live PROJECT.json fallback when message target omitted model/effort
            bound = bus.bind(
                "model-demo",
                "codex",
                self.valid_codex_id,
                self.proj_dir.resolve(),
                "Bound Astra High",
                model="codex-model-example",
                effort="high",
            )
            self.assertEqual(bound["model"], "codex-model-example")
            self.assertEqual(bound["effort"], "high")
            argv_live, _ = rc.command(s_codex, bus)
            self.assertEqual(argv_live[argv_live.index("-m") + 1], "codex-model-example")
            self.assertIn('model_reasoning_effort="high"', argv_live)

            # Opus new_window supports both defaults and custom model/effort
            captured = {}

            def fake_opus_run(cmd, **kw):
                captured["opus_cmd"] = cmd
                sid = cmd[cmd.index("--session-id") + 1]
                out = json.dumps({"type": "system", "session_id": sid, "cwd": str(kw["cwd"])}) + "\n"
                return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr="")

            with patch.object(rc.subprocess, "run", side_effect=fake_opus_run):
                rc.new_window("opus", self.proj_dir.resolve(), "Test New Opus")
                nw_default = captured["opus_cmd"]
                self.assertEqual(nw_default[nw_default.index("--model") + 1], "opus")
                self.assertEqual(nw_default[nw_default.index("--effort") + 1], "medium")

                rc.new_window("opus", self.proj_dir.resolve(), "Test Custom Opus", model="opus", effort="high")
                nw_custom = captured["opus_cmd"]
                self.assertEqual(nw_custom[nw_custom.index("--model") + 1], "opus")
                self.assertEqual(nw_custom[nw_custom.index("--effort") + 1], "high")

            # Codex new_window uses official app-server JSON-RPC with custom model/effort + rollback on turn failure
            def make_fake_app_server(turn_status="completed"):
                sent_requests = []

                class FakeAppServer:
                    def __init__(self, cmd, **kw):
                        self.cmd = cmd
                        self.r_fd, self.w_fd = os.pipe()
                        self.stdout = os.fdopen(self.r_fd, "rb", buffering=0)
                        self.stderr = io.BytesIO(b"")
                        self.stdin = _FakeStdin(self)

                    def _emit(self, obj):
                        os.write(self.w_fd, (json.dumps(obj) + "\n").encode("utf-8"))

                    def handle_line(self, line):
                        msg = json.loads(line)
                        sent_requests.append(msg)
                        m = msg.get("method")
                        rid = msg.get("id")
                        if m == "initialize":
                            self._emit({"id": rid, "result": {}})
                        elif m == "thread/start":
                            p = msg["params"]
                            self._emit({
                                "id": rid,
                                "result": {
                                    "thread": {"id": self.valid_tid, "source": "vscode"},
                                    "model": p["model"],
                                    "reasoningEffort": p["config"]["model_reasoning_effort"],
                                },
                            })
                        elif m in ("thread/name/set", "thread/unsubscribe", "thread/delete"):
                            self._emit({"id": rid, "result": {}})
                        elif m == "turn/start":
                            self._emit({"id": rid, "result": {"turn": {"id": "t-1"}}})
                            self._emit({
                                "method": "turn/completed",
                                "params": {
                                    "threadId": self.valid_tid,
                                    "turn": {
                                        "status": turn_status,
                                        "error": {"message": "boom"} if turn_status != "completed" else None,
                                    },
                                },
                            })

                    def terminate(self):
                        try:
                            os.close(self.w_fd)
                        except OSError:
                            pass
                        try:
                            self.stdout.close()
                        except OSError:
                            pass

                    def wait(self, timeout=None):
                        return 0

                    def kill(self):
                        self.terminate()

                FakeAppServer.valid_tid = self.valid_codex_id

                class _FakeStdin:
                    def __init__(self, srv):
                        self.srv = srv
                        self._buf = bytearray()

                    def write(self, data):
                        self._buf.extend(data)
                        while b"\n" in self._buf:
                            idx = self._buf.index(b"\n")
                            line = bytes(self._buf[:idx]).decode("utf-8")
                            del self._buf[: idx + 1]
                            if line.strip():
                                self.srv.handle_line(line)

                    def flush(self):
                        pass

                    def close(self):
                        pass

                return FakeAppServer, sent_requests

            FakeOk, reqs_ok = make_fake_app_server("completed")
            with patch.object(rc.subprocess, "Popen", FakeOk):
                got_id = rc.new_window(
                    "codex",
                    self.proj_dir.resolve(),
                    "Astra High Desktop",
                    model="codex-model-example",
                    effort="high",
                )
            self.assertEqual(got_id, self.valid_codex_id)
            by_method = {r["method"]: r.get("params") for r in reqs_ok if "method" in r}
            self.assertEqual(by_method["thread/start"]["model"], "codex-model-example")
            self.assertEqual(by_method["thread/start"]["config"]["model_reasoning_effort"], "high")
            self.assertFalse(by_method["thread/start"]["ephemeral"])
            self.assertEqual(by_method["thread/name/set"]["name"], "Astra High Desktop")
            self.assertEqual(by_method["turn/start"]["model"], "codex-model-example")
            self.assertEqual(by_method["turn/start"]["effort"], "high")
            self.assertIn("thread/unsubscribe", by_method)

            # Failed bootstrap turn must roll back via thread/delete and raise
            FakeFail, reqs_fail = make_fake_app_server("failed")
            with patch.object(rc.subprocess, "Popen", FakeFail):
                with self.assertRaisesRegex(ValueError, "bootstrap failed"):
                    rc.new_window(
                        "codex",
                        self.proj_dir.resolve(),
                        "Broken Model",
                        model="codex-model-example",
                        effort="high",
                    )
            self.assertIn("thread/delete", [r.get("method") for r in reqs_fail])

            # Validation rejects unsafe model/effort strings, unknown efforts, and unsupported roles
            with self.assertRaises(ValueError):
                rc.codex_model_args("codex-model-example;rm -rf /", "high")
            with self.assertRaises(ValueError):
                rc.codex_model_args("codex-model-example", "bogus_effort")
            with self.assertRaises(ValueError):
                rc.new_window("gemini", self.proj_dir.resolve(), "Bad", model="codex-model-example")

            # CLI relay.main new-window forwards --model/--effort and persists in PROJECT.json
            new_sid = "01a23999-1111-7222-8333-444455556666"
            with (
                patch.object(relay, "new_window", return_value=new_sid) as mock_nw,
                patch.object(Path, "cwd", return_value=self.proj_dir.resolve()),
            ):
                relay.main(
                    [
                        "--root",
                        str(bus_root),
                        "new-window",
                        "--project",
                        "model-demo",
                        "--role",
                        "codex",
                        "--client-cwd",
                        str(self.proj_dir.resolve()),
                        "--title",
                        "CLI Astra Window",
                        "--model",
                        "codex-model-example",
                        "--effort",
                        "high",
                    ]
                )
            mock_nw.assert_called_once_with(
                "codex",
                self.proj_dir.resolve(),
                "CLI Astra Window",
                model="codex-model-example",
                effort="high",
            )
            pinfo = json.loads((bus_root / "model-demo/PROJECT.json").read_text(encoding="utf-8"))
            w_rec = next(w for w in pinfo["windows"] if w["session_id"] == new_sid)
            self.assertEqual(w_rec["model"], "codex-model-example")
            self.assertEqual(w_rec["effort"], "high")


if __name__ == "__main__":
    unittest.main(verbosity=2)
