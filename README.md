<div align="center">

![Quartet — Four model-tailored engineering rule sets, paired with context-isolated code review on macOS](docs/assets/hero-banner-en.png)

<p align="center">
  <a href="#1-tailored-to-each-model-four-engineering-rule-sets"><img src="https://img.shields.io/badge/rules-Codex_·_Claude_·_Gemini_·_DeepSeek-121726?style=flat-square" alt="Models"></a>
  <a href="#2-split-session-review-authors-never-grade-their-own-diff"><img src="https://img.shields.io/badge/review-12_black--box_checks_+_blind_pass-13261E?style=flat-square" alt="Blind Review"></a>
  <a href="#3-native-macos-coordination--pulse-monitor"><img src="https://img.shields.io/badge/macOS-native_client_file_bus-152234?style=flat-square" alt="macOS Bus"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-1E2638?style=flat-square" alt="License"></a>
</p>

<p>
  <b>English</b> · <a href="README.zh-CN.md">简体中文</a> · <a href="#1-tailored-to-each-model-four-engineering-rule-sets">4-Model Rules</a> · <a href="#2-split-session-review-authors-never-grade-their-own-diff">Split-Session Review</a> · <a href="#3-native-macos-coordination--pulse-monitor">macOS Bus</a> · <a href="#4-quick-start--known-limitations">Quick Start</a>
</p>

<p>
  Stop feeding every AI coding client the same generic prompt—and stop letting the session that wrote a bug review its own diff.<br>
  Drop each model’s tailored engineering rules into any repo standalone, or coordinate all four native clients on macOS.
</p>

</div>

---

## 1. Tailored to Each Model: Four Engineering Rule Sets

Mainstream coding models differ sharply in long-horizon coding depth, architectural taste, cross-stack diagnosis, and how readily they guess when evidence is missing. We distilled daily multi-model production lessons into four standalone rule files—**playing to each model’s natural strength while blocking its recurring failure modes**:

![Four client-specific engineering rule configurations and the failure modes they block](docs/assets/four-agent-rules-en.png)

| Client | Team Role | Specific Failure Modes Blocked by the Rule File | Source Files |
| :--- | :--- | :--- | :--- |
| **Codex** | Heavy Mainline Builder | Trust-boundary validation only · No tiny one-off helpers · Catch weakened test assertions · 2 sign-off checks | [`AGENTS_en.md`](projects/multi-agent-handoff/rules/personal/codex/AGENTS_en.md) · [Startup](projects/multi-agent-handoff/rules/codex/AGENTS_en.md) |
| **Claude Code** | Architectural Gate & Challenger | Main-session focus (no stray refactors) · Read callers first · Challenge bad premises early · Raw output checks | [`CLAUDE_en.md`](projects/multi-agent-handoff/rules/personal/claude/CLAUDE_en.md) · [Startup](projects/multi-agent-handoff/rules/claude/CLAUDE_en.md) |
| **Gemini** | Global Coordinator & Debugger | Verify omitted defaults & middlemen on active call paths · Self-check local facts first · Log-verified provenance | [`engineering-habits_en.md`](projects/multi-agent-handoff/rules/personal/gemini/engineering-habits_en.md) · [Startup](projects/multi-agent-handoff/rules/gemini/engineering_en.md) |
| **DeepSeek** | Checklist & Evidence Auditor | Tag findings (`measured / receipt / self-report / inference`) · Keep unknowns `unaccepted` · Zero fake nits | [`AGENTS_en.md`](projects/multi-agent-handoff/rules/personal/deepseek/AGENTS_en.md) · [Startup](projects/multi-agent-handoff/rules/deepseek/AGENTS_en.md) |

Two shared contracts sit underneath the four model-specific files:
- **Common engineering baseline (§1–2 of each personal file)**: first-principles problem reconstruction; trading a `1–2%` local theoretical edge for simpler code and load headroom; tracing existing locks/defaults before editing; reconciling `P99` denominators; separating formal deliverables (*proposals* / *TBD*) from plain direct chat.
- **Multi-client collaboration contract ([`team_en.md`](projects/multi-agent-handoff/rules/team_en.md))**: development and testing **must use separate session IDs** (authors never sign off their own tests; testers never edit implementation code); handoffs never replace approved sources with lossy token-saving summaries; static, offline, live, device, and human checks stay in separate evidence tiers.

<details>
<summary>Inspect verbatim rule excerpts & anonymization notes</summary>

From [`rules/personal/codex/AGENTS_en.md`](projects/multi-agent-handoff/rules/personal/codex/AGENTS_en.md) §3.1–3.2:
> - Validate external data at trust boundaries, then rely on types and established invariants internally (re-check only at new trust boundaries or where invariants can break).
> - Keep single-use logic inline unless extraction clearly improves readability, isolation, or testing; catch exceptions only when recovering, translating errors, adding context, or cleaning up resources; keep cohesive logic in one readable function rather than forcing splits; run existing tests and proportionate verification normally during acceptance.
> - **Review other contributors’ work**. Trace the actual execution path and compare code, configuration, tests, reports, and raw records. Look for weakened assertions, shortcuts that only work for specific fixtures, skipped failures, and swallowed errors.
> - **Two checks before sign-off**. Complete both checks before finalizing a design, making a technical trade-off, proposing a fix, reporting a blocker, or delivering a milestone.
>   1. **Engineering cybernetics**. Could one transient component failure disable the entire system indefinitely? Check whether one-way safeguards could prevent the system from recovering on its own. Verify that a bounded, observable negative feedback loop contains the failure and allows recovery. Check for dependencies on fragile build details or private fields and for disproportionate tests on components that do not limit the overall result.
>   2. **First principles**. Trace the user-visible outcome to the mechanism that produces it. Distinguish risks on production paths from fixture artifacts, unlikely combinations of edge cases, and changed assumptions. Justify each new abstraction, safeguard, lock, or recommendation to suspend work. Simplify first and keep unverified local concerns from blocking the main effort.

From [`rules/personal/deepseek/AGENTS_en.md`](projects/multi-agent-handoff/rules/personal/deepseek/AGENTS_en.md) §2.4:
> - Label key findings as measured evidence, a receipt, a self-report, or an inference. If critical evidence is missing, keep the work unaccepted and state what would resolve it. Preserve evidence levels during acceptance.
> - Before concluding, state independence limits: who implemented the work, which reports the reviewer saw, and whether the review was blind.
> - Stop when the main goal is reached. Label optional advice as non-blocking and keep it outside the verdict.

*Note: `personal/` templates retain optional local tool references at the end of §3 (`planning-with-files`, `RTK`, `<skills_dir>` dashboard templates, example model IDs), and multi-client startup files retain a team English-style preference line; trim trailing environment-specific lines for your repo.*

</details>

---

## 2. Split-Session Review: Authors Never Grade Their Own Diff

Per-model rules discipline coding habits, yet cannot remove **same-context anchoring**: a session reviewing code it just wrote evaluates the diff inside the exact assumptions that caused the bug—and pasting the author’s explanation into another chat transfers that blind spot to the reviewer.

[![Same-session self-review missing a state-reentry bug vs. model-specific rules and isolated review sessions](docs/assets/hero-workflow-demo.gif)](docs/assets/hero-workflow-demo.mp4)

<p align="center">
  <a href="docs/assets/hero-workflow-demo.mp4">Watch 1600×880 HD MP4</a> · <a href="projects/multi-agent-handoff/relay/review_cases_en.json">12 Black-Box Checks JSON</a> · <a href="projects/multi-agent-handoff/relay/skill/review_en.md">Review CLI Reference</a>
</p>

In a simple *"10 minutes to pick up after being called"* requirement: if a customer is called at `12:00`, leaves, rejoins, and gets called again at `12:02`, an expiry callback keyed only on `customer_id` instead of `call_id` fires at `12:10` and cancels the active reservation after 8 minutes. `Quartet` catches unstated assumptions by physically separating the contexts:

![Four per-model rule sets, two isolated read-only review rooms, and the local macOS file bus](docs/assets/architecture-en.png)

- **Freeze candidate, strip self-justifications**: The builder stops writing and hands off an immutable version; the coordinator preserves verbatim user wording while stripping author rationales, past answers, and guesses prior to first judgment.
- **Two-stage black-box (`02A`) + zero-rubric challenger (`02B`)**: Room A must answer all [**12 universal observable checks**](projects/multi-agent-handoff/relay/review_cases_en.json) (uncovered scope, final user-visible step, retry recovery, product-vs-simulation error separation, etc.) before unlocking historical bugs for that module; Room B sees zero checklists and hunts reachable failure paths from real callers.
- **Hold-on-omitted-item gate & independent retest**: Any unanswered check keeps follow-up stages locked even if mentioned in prose elsewhere ([`test_review.py`](projects/multi-agent-handoff/relay/test_review.py)), and fixes close only after an independent test session verifies both paths.

---

## 3. Native macOS Coordination & Pulse Monitor

When running Codex Desktop, Claude Code CLI, Antigravity, and DeepSeek Harness side by side on one Mac, **each model stays inside its official native client—reusing your existing logins and monthly subscriptions** with zero proxy APIs or manual clipboard relays:

[![Pulse monitor tracking local file handoffs, SHA-256 read receipts, and isolated review completion](docs/assets/multi-agent-pulse-demo.gif)](docs/assets/multi-agent-pulse-demo.mp4)

<p align="center">
  <a href="docs/assets/multi-agent-pulse-demo.mp4">Watch 1600×860 HD MP4</a> · <a href="projects/multi-agent-handoff/README_en.md">macOS Setup Guide</a> · <a href="projects/multi-agent-handoff/pulse/README_en.md">Pulse Configuration</a>
</p>

- **In-place session wakeup**: Bind each active window once via `agent-handoff bind`; when the coordinator runs `send` or `review launch`, local adapters wake the target client in place to `read` and `reply`.
- **“Opened” is never confused with “verified”**: The local file bus and review state machine record distinct receipts for **sent → SHA-256 read → complete reports → recorded decision → independent retest**, while `Pulse` polls stage progress, message summaries, and worktree receipts every 5 seconds.

---

## 4. Quick Start & Known Limitations

Adopt only the layer you need:

**1. Grab a standalone model rule file (Cross-platform · Zero install)**
```sh
RAW="https://raw.githubusercontent.com/MagicKidd/quartet/master/projects/multi-agent-handoff/rules/personal"
curl -fsSL "$RAW/codex/AGENTS_en.md" -o AGENTS.md    # Codex personal engineering rules
curl -fsSL "$RAW/claude/CLAUDE_en.md" -o CLAUDE.md   # Claude Code personal engineering rules
```

**2. Install the self-contained split-session review skill (Cross-platform · Includes all 12 black-box checks)**
```sh
npx skills add MagicKidd/quartet
```
> Without the macOS daemon, open two fresh read-only sessions and ask them to run `Pass A` and `Pass B` in [`SKILL.md`](skills/multi-agent-handoff/SKILL.md) against your frozen diff.

**3. Run the offline gate self-test & wire up native macOS clients**
```sh
git clone --depth 1 https://github.com/MagicKidd/quartet.git
python3 -B -m unittest discover -v -s quartet/projects/multi-agent-handoff/relay -p "test_review.py"
```
> Full macOS wiring guide: [`projects/multi-agent-handoff/README_en.md`](projects/multi-agent-handoff/README_en.md).

<details>
<summary>Repository layout & full 71-test offline suite</summary>

```text
.
├── skills/multi-agent-handoff/SKILL.md          # Self-contained split-session review skill (bundles 12 checks)
├── projects/multi-agent-handoff/
│   ├── rules/
│   │   ├── team.md / team_en.md                 # Multi-client contract (split dev/test IDs, lossless briefs)
│   │   ├── personal/{codex,claude,gemini,deepseek}/  # Standalone personal engineering rules (ZH / EN)
│   │   └── {codex,claude,gemini,deepseek}/      # Multi-session project startup rules (ZH / EN)
│   ├── relay/
│   │   ├── relay.py / handoff_queue.py / review_stage.py / install_local.py
│   │   ├── review_cases.json / review_cases_en.json  # 12 universal observable black-box checks (ZH / EN)
│   │   └── test_*.py / test_deepseek_desktop.mjs     # 68 Python stdlib tests + 3 Node adapter tests
│   └── pulse/                                   # 5-second polling Pulse status panel source
└── scripts/media/render.mjs                     # Chromium @2x + FFmpeg bilingual visual renderer
```

Run all 71 offline tests locally (Python 3.11+ stdlib & Node.js 22; writes only to temp directories):
```sh
python3 -B -m unittest discover -s projects/multi-agent-handoff/relay
node --test projects/multi-agent-handoff/relay/test_deepseek_desktop.mjs
```

</details>

### Scope & Known Limitations

- **Rules & skill work everywhere; automated window bus is macOS-only**: Everything under `rules/` and `skills/` is plain Markdown for Linux, Windows, or macOS. Automated window wakeup in `install_local.py` requires macOS (`launchd`, local Unix domain sockets, and local client session stores).
- **Offline tests verify queue & gate mechanics, not live LLM quality**: The 71 offline tests exercise file locking, read receipts, and hold-on-missing-answer gating using synthetic fixtures (zero network or API keys).
- **Back up user directories before live installation**: `install_local.py` writes to `~/.local`, `~/.codex`, `~/.claude`, `~/.gemini` (including the Antigravity sidecar/allowlist), `~/.dsh`, and `~/Library/LaunchAgents` (injecting the Chinese collaboration block by default; English equivalents live under `rules/*/*_en.md` and `relay/skill/SKILL_en.md`). Back up first and test in a separate macOS user account. Released under the [MIT License](LICENSE).
