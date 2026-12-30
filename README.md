<p align="center">
  <b>English</b> · <a href="README.zh-CN.md">简体中文</a> · <a href="#pick-the-layer-that-fits-your-setup">Quick Start</a> · <a href="#1-four-model-specific-engineering-rule-files">4-Model Rules</a> · <a href="#2-split-coding-and-review-into-separate-sessions">Split-Session Review</a> · <a href="#3-automated-macos-coordination--pulse-monitor">macOS Bus &amp; Pulse</a> · <a href="#scope--known-limitations">Limitations</a>
</p>

# Agentic Coding Workflow

**Enforce production-grade engineering discipline and context-isolated code review across AI coding agents.**

Relying on default prompts and a single chat window for real software projects quickly turns into a firefighting loop: agents alter existing safeguards or defaults without checking what they protect, scatter defensive null checks and tiny helpers, weaken test assertions to force green runs, and miss their own blind spots whenever the session that wrote the code also reviews it. This repository open-sources three **independently usable** layers:

- **Constrain a single coding agent’s engineering habits** — Dedicated startup rule files for **Codex, Claude Code, Gemini, and DeepSeek**, matched to each model’s strengths and recurring failure patterns (plain Markdown; drop into any repo standalone).
- **Physically separate coding from code review** — Isolate the author session from a two-stage black-box check (12 observable criteria + project regressions) and a zero-rubric adversarial pass so hidden edge cases aren’t rubber-stamped.
- **Coordinate four models as one team on macOS** — Keep each model inside its official native client (reusing your existing client logins and subscriptions with zero third-party proxy APIs) while a local file bus enforces `sent → read → complete reports → decided → retested` and `Pulse` polls project & message status every 5 seconds.

[![Same-session self-review missing a state-reentry bug vs. model-specific rules and isolated review sessions](docs/assets/hero-workflow-demo.gif)](docs/assets/hero-workflow-demo.mp4)

<p align="center">
  <a href="docs/assets/hero-workflow-demo.mp4">Watch 1600×900 HD MP4</a> · <a href="projects/multi-agent-handoff/rules/README_en.md">4-Model Rule Directory</a> · <a href="projects/multi-agent-handoff/relay/review_cases_en.json">12 Black-Box Checks JSON</a> · <a href="projects/multi-agent-handoff/README_en.md">macOS Setup Guide</a>
</p>

---

## Pick the Layer That Fits Your Setup

You do not need to install the whole stack. Start with the lightest layer that solves your bottleneck:

**1. You mainly use one AI coding tool and want tighter code changes, intact safeguards, and honest verification reports (Cross-platform · Zero install)**
Drop the personal rule file written for your client into your repository (§1–§3.1 work out of the box; trim optional local skill/tool paragraphs at the end to fit your setup—see the [four-model breakdown & verbatim excerpts](#1-four-model-specific-engineering-rule-files) below):
```sh
# Download the standalone rule template for Codex or Claude Code (plain Markdown, zero runtime dependencies)
curl -fsSL https://raw.githubusercontent.com/MagicKidd/agentic-coding-workflow/master/projects/multi-agent-handoff/rules/personal/codex/AGENTS_en.md -o AGENTS.md
curl -fsSL https://raw.githubusercontent.com/MagicKidd/agentic-coding-workflow/master/projects/multi-agent-handoff/rules/personal/claude/CLAUDE_en.md -o CLAUDE.md
```

**2. You want a repeatable “author vs. isolated blind reviewers” gate in your existing editor, CLI, or team workflow (Cross-platform · 1 command)**
Install the self-contained [`skills/multi-agent-handoff/SKILL.md`](skills/multi-agent-handoff/SKILL.md) (bundles all 12 universal black-box checks and the zero-rubric adversarial procedure; without the macOS bus, open two fresh read-only sessions and ask them to run `Pass A` and `Pass B` against your frozen diff):
```sh
npx skills add MagicKidd/agentic-coding-workflow
```

**3. You run multiple models side by side on a Mac and want automated task routing without manual copy-pasting or context leakage (macOS local bus)**
First run the offline gate self-test (2 Python 3.11+ stdlib tests exercising two-stage progression and hold-on-missing-answer blocking in temp directories—zero API keys, zero config changes):
```sh
git clone --depth 1 https://github.com/MagicKidd/agentic-coding-workflow.git
python3 -B -m unittest discover -v -s agentic-coding-workflow/projects/multi-agent-handoff/relay -p "test_review.py"
```
Then follow [`projects/multi-agent-handoff/README_en.md`](projects/multi-agent-handoff/README_en.md) to wire up your local clients.

---

## 1. Four Model-Specific Engineering Rule Files

Most generic `AGENTS.md` / `CLAUDE.md` templates fail because *"act like a senior engineer and write clean code"* puts zero concrete constraints on how different models actually misbehave under pressure: one model excels at deep implementation yet scatters speculative null guards and tiny one-off helpers, another has sharp architectural taste yet burns expensive quota refactoring healthy code, and another guesses instead of flagging missing evidence.

[`projects/multi-agent-handoff/rules/`](projects/multi-agent-handoff/rules/README_en.md) provides four anonymized rule sets exported from daily multi-model production work—**assigning each model to its natural strength while blocking its specific failure modes**:

![Overview of the four client-specific rule files and the specific behaviors they constrain](docs/assets/four-agent-rules.svg)

| Client & Model | Capability Unlocked (Team Role) | Specific Failure Modes Blocked by the Rule File | Read / Reuse |
| --- | --- | --- | --- |
| **Codex**<br>OpenAI models | **Heavy Architecture & Mainline Builder**<br>Executes complex designs and long-horizon implementations | • **No defensive clutter or fragmented helpers**: validate external input at trust boundaries and rely on types/invariants internally; keep single-call cohesive logic in one readable function.<br>• **Catch test-gaming shortcuts**: during review, trace real call paths for weakened assertions, fixture-specific shortcuts, swallowed exceptions, or undocumented default shifts.<br>• **Two mandatory pre-delivery checks**: ① *Engineering Cybernetics* (can a transient single-component fault permanently wedge self-recovery, or was heavy validation placed on a non-bottleneck?) ② *First Principles* (real production risk vs. test-fixture illusion). | [Personal `AGENTS_en.md`](projects/multi-agent-handoff/rules/personal/codex/AGENTS_en.md)<br>[Project Startup](projects/multi-agent-handoff/rules/codex/AGENTS_en.md) |
| **Claude Code**<br>Claude Opus | **Architectural Gatekeeper & Challenger**<br>Focuses high-cost reasoning on critical design gates and adversarial review | • **Main-session focus; leave healthy code untouched**: execute directly in the main session unless parallel research or strict context isolation is needed; never refactor healthy unrelated code (note adjacent ideas in one sentence for the user).<br>• **Read direct callers & push back on bad premises upfront**: inspect callers and hidden invariants before editing; challenge shaky assumptions or over-engineered interfaces *before* writing code.<br>• **Strict secret, outbound & raw-output discipline**: never migrate legacy tokens/hooks or plaintext credential stores; get explicit confirmation before outbound transfers; verify against uncompressed raw command output and never simulate tool success. | [Personal `CLAUDE_en.md`](projects/multi-agent-handoff/rules/personal/claude/CLAUDE_en.md)<br>[Project Startup](projects/multi-agent-handoff/rules/claude/CLAUDE_en.md) |
| **Gemini**<br>Antigravity | **Global Coordinator & Cross-Layer Debugger**<br>Isolates subtle cross-stack bugs and tracks multi-session provenance | • **Verify hidden defaults & middlemen on the active call path**: check architecture boundaries, omitted config fields that default to enabled, silent proxies/middleware/hooks, and port/lock contention—confirming a suspect is on the active call path before blaming it.<br>• **Self-check local facts before asking**: filter every outgoing question against code, configs, lockfiles, manifests, Git history, and logs first (without browsing restricted external folders), saving questions for real trade-offs and approvals.<br>• **Boundary-scoped routing & runtime provenance**: define read/write scope per task and record log-verified `channel · model · effort` metadata on status views. | [Personal `engineering-habits_en.md`](projects/multi-agent-handoff/rules/personal/gemini/engineering-habits_en.md)<br>[Project Startup](projects/multi-agent-handoff/rules/gemini/engineering_en.md) |
| **DeepSeek Harness**<br>DeepSeek models | **Honest Auditor & Scoped Verifier**<br>Runs thorough, low-cost checklist and handoff audits (reviewed by Codex) | • **Tag every claim by evidence tier & leave unknowns blank**: label findings as `measured evidence, a receipt, a self-report, or an inference` plus independence limits (author, reports seen, blind status); keep work `unaccepted` when critical proof is missing instead of guessing.<br>• **Report clean passes plainly**: check every required angle, but when no defect exists, say so directly and keep optional advice under `non-blocking` outside the verdict.<br>• **Controlled assignment & strict folder fence**: accept tasks only when explicitly assigned, and never wander outside the task directory just to clear open questions. | [Personal `AGENTS_en.md`](projects/multi-agent-handoff/rules/personal/deepseek/AGENTS_en.md)<br>[Project Startup](projects/multi-agent-handoff/rules/deepseek/AGENTS_en.md) |

> Note: These files were anonymized from a live workstation setup—the `personal/` templates retain optional local skill/tool references at the end of §3 (such as `planning-with-files`, `RTK`, `<skills_dir>` dashboard templates, and example model IDs), while the multi-client startup files (`rules/{codex,claude,...}/` and `team_en.md`) retain an internal English-style line. Trim trailing environment-specific paragraphs to fit your project.

Underneath the client-specific clauses sit two shared engineering layers:
1. **Common engineering baseline inside all four personal files (§1–2)**: step back to reconstruct tangled problems from first principles; gladly trade a `1–2%` local theoretical edge for simpler code and load headroom, stopping once targets are met; trace what an existing lock or default config protects and back up before editing; reconcile scope, units, time windows, and double-counting before acting on metrics or `P99`; and separate formal deliverables (suggestions marked *proposals*, missing thresholds *TBD*) from plain direct chat.
2. **Multi-client collaboration contract ([`team_en.md`](projects/multi-agent-handoff/rules/team_en.md))**: development and testing **must run in separate session IDs** (the coding session never signs off its own tests, and the testing session never modifies implementation code); cross-session handoffs **never replace approved source material with lossy token-saving summaries** (preserving verbatim user wording, excluded options, and boundaries); and static checks, offline fixtures, live services, physical devices, and human acceptance are tracked separately.

<details>
<summary>Inspect verbatim excerpts from the rule files</summary>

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

</details>

---

## 2. Split Coding and Review Into Separate Sessions

Even strong per-model rules cannot overcome **same-context anchoring**: the session that wrote a patch evaluates its diff inside the exact assumptions it made while introducing the bug—and copy-pasting the author’s commentary into a second window transfers those assumptions straight to the reviewer.

Consider a minimal state-reentry bug from a one-line requirement: *“Give each customer ten minutes to pick up their order after we call their number.”*
- `12:00`: A customer is called first; the code schedules a `12:10` expiry callback keyed by `customer_id`, and the customer leaves the queue.
- `12:02`: The same customer rejoins and gets called again—their new pickup window should stay valid until `12:12`.
- `12:10`: Only **8 minutes** into the second call, the stale `12:00` callback fires. Because it checks only `customer_id` rather than the specific `call_id`, it cancels the active reservation early.

To surface assumptions the author never thought to test, [`relay/skill/review_en.md`](projects/multi-agent-handoff/relay/skill/review_en.md) freezes the candidate and dispatches it into **two fresh read-only review sessions**:

![How per-client startup rules, two isolated review sessions, and the local file bus fit together](docs/assets/architecture-overview.svg)

1. **Freeze candidate & strip author rationales**: The coding session stops writing and hands off an immutable version; the coordinator preserves verbatim user wording and constraints while stripping author self-reviews, historical answers, and coordinator guesses before first judgment.
2. **Collect two independent first opinions**:
   - **02A Two-stage black-box session (`blackbox` — prevents regressions without rubric tunnel vision)**: must first answer all [**12 shared observable checks (`review_cases_en.json`)**](projects/multi-agent-handoff/relay/review_cases_en.json), spanning **promised scope & final user-experienced step** (`scope / result / boundary`), **component ownership & local-vs-global trade-offs** (`ownership / burden / tradeoff`), **alternate-entry coverage, data dependencies & retry recovery** (`coverage / dependency / recovery`), and **control-backed attribution & product-vs-simulation error separation** (`attribution / measurement / cost`). Only after all 12 items are submitted does the queue unlock matching historical bug cases for that module.
   - **02B Zero-rubric adversarial session (`reverse` — hunts unstated assumptions)**: sees neither checklist—only original intent, constraints, and frozen code—and traces reachable failure scenarios against existing protections.
3. **Hold-on-omitted-item gate & independent retest**: Leaving any required item unanswered keeps follow-up stages locked even if another answer mentions its ID in prose (verified in [`test_review.py`](projects/multi-agent-handoff/relay/test_review.py)). Fixes close only after an independent test session verifies both stale-timer isolation and normal 10-minute expiry.

---

## 3. Automated macOS Coordination & Pulse Monitor

When running Codex Desktop, Claude Code CLI, Antigravity (Gemini), and DeepSeek Harness side by side on one Mac, `projects/multi-agent-handoff` eliminates manual clipboard routing so you stay focused on architecture and decisions:

- **Stay inside official native clients & reuse your existing subscriptions**: No third-party chat wrapper or extra pay-per-token proxy APIs required. Bind each active session once with `agent-handoff bind`, dispatch tasks from the coordinator via `send` or `review launch`, and let native adapters wake addressed windows in place to `read` and `reply`.
- **Separate “opened” from “verified”**: The local file bus and review state machine enforce distinct receipts for **sent → SHA-256 read → complete reports → recorded decision → independent retest**, while the optional `Pulse` sidebar panel polls stage progress, recent bus message summaries, and worktree/receipt state every 5 seconds.

[![Pulse panel tracking local task dispatch, read receipts, and isolated review completion](docs/assets/multi-agent-pulse-demo.gif)](docs/assets/multi-agent-pulse-demo.mp4)

<p align="center">
  <a href="docs/assets/multi-agent-pulse-demo.mp4">Watch 1600×900 HD MP4</a> · <a href="projects/multi-agent-handoff/README_en.md">macOS setup &amp; isolated temp-dir demo</a> · <a href="projects/multi-agent-handoff/pulse/README_en.md">Pulse build &amp; configuration</a>
</p>

### Repository Structure

```text
.
├── skills/multi-agent-handoff/SKILL.md          # Self-contained split-session review skill (bundles all 12 black-box checks)
├── projects/multi-agent-handoff/
│   ├── rules/
│   │   ├── team.md / team_en.md                 # Multi-client collaboration rules (split dev/test IDs, lossless briefs)
│   │   ├── personal/{codex,claude,gemini,deepseek}/  # Standalone personal engineering rules per client (ZH / EN)
│   │   └── {codex,claude,gemini,deepseek}/      # Per-client startup rules for multi-session handoffs (ZH / EN)
│   ├── relay/
│   │   ├── relay.py / handoff_queue.py / review_stage.py / install_local.py  # File bus, review state machine & macOS installer
│   │   ├── review_cases.json / review_cases_en.json  # 12 universal observable black-box check definitions (ZH / EN)
│   │   └── test_*.py / test_deepseek_desktop.mjs     # 68 Python stdlib unit tests + 3 Node client-adapter tests
│   └── pulse/                                   # 5-second polling Pulse status panel source & build script
└── scripts/media/render.mjs                     # Deterministic code renderer for the repo's MP4s, GIFs & SVGs
```

---

## Scope & Known Limitations

- **Rules & skill are cross-platform; automated window bus is macOS-only**: Everything under `rules/` and `skills/` is plain Markdown usable on Linux, Windows, or macOS. Automated window wakeup and background workers in `relay/install_local.py` target **macOS** (`launchd`, local Unix domain sockets, and local client session directories).
- **Offline tests validate queue & gate mechanics, not live LLM quality**: Running the 71 offline tests below exercises file locking, routing, read receipts, and hold-on-missing-answer review gating in temporary directories using synthetic fixtures (no network or API keys required). It does **not** benchmark live model reasoning:
  ```sh
  python3 -B -m unittest discover -s projects/multi-agent-handoff/relay
  node --test projects/multi-agent-handoff/relay/test_deepseek_desktop.mjs
  ```
- **Back up user directories before live client wiring**: Running `install_local.py` writes startup rule blocks, hooks, a CLI wrapper, an Antigravity sidecar/allowlist entry, and three `launchd` workers across `~/.local`, `~/.codex`, `~/.claude`, `~/.gemini`, `~/.dsh`, and `~/Library/LaunchAgents` (injecting the Chinese collaboration block by default; English equivalents live under `rules/*/*_en.md` and `relay/skill/SKILL_en.md`). Back up those directories and validate in a test macOS account first; model authentication and quotas remain managed by each native client.
- **License**: [MIT License](LICENSE).
