<p align="center">
  <b>English</b> · <a href="README.zh-CN.md">简体中文</a> · <a href="#1-four-model-specific-engineering-rule-files-standalone">4-Model Rules</a> · <a href="#2-separate-sessions-for-coding-and-review">Separate Review Sessions</a> · <a href="#3-automated-macos-handoffs--pulse-status-panel">macOS Bus &amp; Pulse</a> · <a href="#scope--known-limitations">Scope &amp; Limitations</a>
</p>

# Agentic Coding Workflow

**Concrete engineering rules for individual AI coding clients, plus local macOS automation to split coding and code review across separate sessions without manual copy-pasting.**

Using AI coding agents on real, multi-file codebases usually hits three practical problems:
1. **Default prompts leave risky engineering habits unchecked**: agents modify existing locks or default configs without checking what they protect, scatter defensive null checks and single-use helper functions everywhere, or treat green mock unit tests as proof that production works.
2. **An AI session reviewing its own code shares its own blind spots**: when coding, testing, and code review happen inside the same chat context, the model evaluates the diff under the exact assumptions it made while writing the bug.
3. **Using multiple models together turns you into a human clipboard router**: running Codex for implementation, Claude Opus for architectural review, and Gemini for coordination normally means manually copying code and replies across windows—and accidentally pasting one model’s explanation into another window biases the review.

This repository breaks our daily multi-model setup into **three standalone layers** you can adopt independently or together:

| What you can use it for | Requirements | How to start |
| --- | --- | --- |
| **1. Put concrete engineering rules on a single coding agent**<br>Separate `AGENTS.md` / `CLAUDE.md` rule files written for **Codex, Claude Code, Gemini, and DeepSeek** | Plain Markdown; works on any OS and with any single client | Copy the rule file for your client into your repository (see [comparison & verbatim excerpts](#1-four-model-specific-engineering-rule-files-standalone)) |
| **2. Add a structured split-session review workflow**<br>Self-contained skill separating the author session from two read-only review sessions (includes all 12 black-box checks + zero-rubric adversarial pass) | Any client supporting `SKILL.md` directories | `npx skills add MagicKidd/agentic-coding-workflow` (installs [`skills/multi-agent-handoff/SKILL.md`](skills/multi-agent-handoff/SKILL.md)) |
| **3. Connect four native clients on one Mac without copy-pasting**<br>Local file bus that routes tasks, launches isolated review sessions, and updates the `Pulse` status panel every 5 s | macOS, Python 3.11+, Node.js 22, authenticated local clients (back up user configs first) | Run the 10-second offline review-queue walkthrough first (Python stdlib only, temp dir only):<br>`git clone --depth 1 https://github.com/MagicKidd/agentic-coding-workflow.git && python3 -B -m unittest discover -v -s agentic-coding-workflow/projects/multi-agent-handoff/relay -p "test_review.py"`<br>Full macOS setup: [`projects/multi-agent-handoff/README_en.md`](projects/multi-agent-handoff/README_en.md) |

[![Same-session self-review vs. separate sessions for coding and code review](docs/assets/hero-workflow-demo.gif)](docs/assets/hero-workflow-demo.mp4)

<p align="center">
  <a href="docs/assets/hero-workflow-demo.mp4">1600×900 MP4</a> · <a href="projects/multi-agent-handoff/rules/README_en.md">Rule loading guide</a> · <a href="projects/multi-agent-handoff/relay/skill/review_en.md">Review CLI commands</a> · <a href="projects/multi-agent-handoff/relay/test_review.py">Offline queue test source</a>
</p>

---

## 1. Four Model-Specific Engineering Rule Files (Standalone)

Mainstream coding models differ significantly in token cost, long-horizon implementation depth, refactoring aggressiveness, and how readily they guess when facts are missing. Using one generic *"write clean code"* prompt across every client wastes high-cost reasoning quota on mechanical edits and fails to block model-specific failure patterns.

[`projects/multi-agent-handoff/rules/`](projects/multi-agent-handoff/rules/README_en.md) provides four anonymized rule configurations exported from a real workstation setup:

![Overview of the four client-specific rule files and the specific behaviors they constrain](docs/assets/four-agent-rules.svg)

| Client & Model | What It Is Assigned To Do | Client-Specific Behaviors Constrained by the File | Rule Files (Click to Read) |
| --- | --- | --- | --- |
| **Codex**<br>OpenAI models | Complex design execution, mainline implementation, and bug fixes | • **Validate at trust boundaries; keep cohesive functions intact**: validate external data at trust boundaries while relying on types and established invariants internally (no speculative low-probability guards or blanket `try/catch`); keep single-call cohesive logic in place instead of splitting tiny helpers.<br>• **Audit test-gaming shortcuts**: when reviewing contributions, trace real call paths for weakened assertions, fixture-specific shortcuts, swallowed failures, or undocumented default changes.<br>• **Two mandatory pre-delivery checks**: ① *Engineering Cybernetics* (can a transient single-component fault permanently wedge self-recovery, or was heavy validation placed on a non-bottleneck?) ② *First Principles* (real production risk vs. test-fixture illusion). | [Personal `AGENTS_en.md`](projects/multi-agent-handoff/rules/personal/codex/AGENTS_en.md)<br>[Project Startup](projects/multi-agent-handoff/rules/codex/AGENTS_en.md) |
| **Claude Code**<br>Claude Opus | Architectural gates, core design, and adversarial review | • **Work directly in the main session; leave healthy code alone**: avoid spawning subagents unless parallel read-only research or strict context isolation is needed; do not refactor healthy, unrelated code (flag adjacent ideas in one sentence for user decision).<br>• **Read direct callers first & challenge faulty premises early**: inspect target files, direct callers, and hidden invariants before editing; push back on shaky premises or over-engineered interfaces before writing code (and verify reachable counterexamples first during adversarial review).<br>• **Strict credential, outbound & raw-output discipline**: never migrate legacy tokens/hooks or plaintext credential stores; obtain explicit confirmation before any outbound data transfer; verify against uncompressed raw command output and never simulate tool success. | [Personal `CLAUDE_en.md`](projects/multi-agent-handoff/rules/personal/claude/CLAUDE_en.md)<br>[Project Startup](projects/multi-agent-handoff/rules/claude/CLAUDE_en.md) |
| **Gemini**<br>Antigravity | Project coordination, cross-layer debugging, and runtime provenance | • **Verify cross-layer suspects on the active call path**: check architecture boundaries, omitted config fields that default to enabled, silent proxies/middleware/hooks, and port/lock contention—confirming a suspect sits on the active call path before blaming it.<br>• **Self-check local facts before asking the user**: scan every outgoing question and verify facts checkable in code, configs, lockfiles, manifests, Git history, or logs locally, without browsing restricted data outside the project.<br>• **Scoped handoffs & runtime provenance**: break assignments down by delivery/verification boundaries and record log-verified `channel · model · effort` metadata per task on status boards. | [Personal `engineering-habits_en.md`](projects/multi-agent-handoff/rules/personal/gemini/engineering-habits_en.md)<br>[Project Startup](projects/multi-agent-handoff/rules/gemini/engineering_en.md) |
| **DeepSeek Harness**<br>DeepSeek models | Assigned rule checks, handoff audits, and gap verification (reviewed by Codex) | • **Tag every claim by evidence tier & leave unknowns blank**: label judgments as `measured / receipt / self-reported / inferred` alongside independence limits (author, reports seen, blind status); mark missing proof `unverified` with recovery conditions instead of guessing.<br>• **Report clean states plainly**: inspect thoroughly, but when no defect exists, say so directly and keep extra suggestions under `non-blocking` rather than inventing nitpicks.<br>• **Controlled assignment & directory fence**: accept tasks only when explicitly assigned by the lead, and never browse outside the current task folder just to clear open questions. | [Personal `AGENTS_en.md`](projects/multi-agent-handoff/rules/personal/deepseek/AGENTS_en.md)<br>[Project Startup](projects/multi-agent-handoff/rules/deepseek/AGENTS_en.md) |

If you only use one coding client, download its personal rule template directly (note: exported files retain anonymized `<skills_dir>` placeholders, example model IDs, and an internal English-style preference line that you can trim for your environment):
```sh
# Example: copy Codex's AGENTS.md or Claude Code's CLAUDE.md into your current repo
curl -fsSL https://raw.githubusercontent.com/MagicKidd/agentic-coding-workflow/master/projects/multi-agent-handoff/rules/personal/codex/AGENTS_en.md -o AGENTS.md
curl -fsSL https://raw.githubusercontent.com/MagicKidd/agentic-coding-workflow/master/projects/multi-agent-handoff/rules/personal/claude/CLAUDE_en.md -o CLAUDE.md
```

Two shared layers sit underneath these client-specific files:
- **Common engineering baseline inside all four personal files (§1–2)**: reconstruct problems from first principles; trade a `1–2%` local theoretical edge for simpler code and load headroom, stopping once requirements are met; inspect what an existing lock or default config protects and back up before editing; align scope, units, time windows, and double-counting before acting on metrics or `P99`; and separate formal deliverables (where suggestions are marked *proposals* and missing thresholds *TBD*) from plain direct chat.
- **Multi-client collaboration contract ([`team_en.md`](projects/multi-agent-handoff/rules/team_en.md))**: development and testing **must use separate session IDs** (the coding session never runs its own sign-off tests, and the testing session never edits production code); cross-session messages **never replace approved source material with lossy token-saving summaries** (preserving verbatim user wording, excluded options, and boundaries); and static checks, live runs, device checks, and human acceptance are recorded separately.

<details>
<summary>Inspect verbatim excerpts from the rule files</summary>

From [`rules/personal/codex/AGENTS_en.md`](projects/multi-agent-handoff/rules/personal/codex/AGENTS_en.md) §3.1–3.2:
> - Validate external data at trust boundaries; rely on types and established invariants internally. Recheck only at new trust boundaries or where invariants can break... Keep single-use logic in place. Split only when it clearly improves readability, isolation, or testing.
> - **Reviewing other contributors' work**: Trace code, configs, tests, reports, and raw logs along actual call paths. Check whether assertions were weakened, implementations took fixture-specific shortcuts, or failures were skipped or swallowed.
> - **Complete two self-checks before finalizing or delivering**:
>   1. **Engineering Cybernetics**: Could an occasional single-component failure bring the whole system to a permanent halt? Check whether overly strict one-way protections strip away self-recovery... or place heavy validation on a non-bottleneck path.
>   2. **First Principles**: Trace from user-observable outcomes to actual mechanisms. Separate production-path risks, test-fixture illusions, remote compound conditions, and changed premises.

From [`rules/personal/deepseek/AGENTS_en.md`](projects/multi-agent-handoff/rules/personal/deepseek/AGENTS_en.md) §2.4:
> - Before concluding, tag key judgments by evidence type: `measured / receipt / self-reported / inferred`. When a required tier is missing, mark `unverified` with recovery conditions instead of substituting lower-tier proof.
> - State independence limits upfront: who implemented the change, whose reports were seen, and whether the check was blind.
> - Stop once the primary goal is met; list extra suggestions separately as `non-blocking`.

</details>

---

## 2. Separate Sessions for Coding and Review

Good single-agent rules still cannot solve **same-context blind spots**: an AI session reviewing the code it just wrote evaluates it inside the same implicit assumptions.

Here is a concrete example from a simple requirement: *“Give each customer ten minutes to pick up their order after we call their number.”*
- `12:00`: A customer is called first; the code schedules a `12:10` expiry timer keyed by `customer_id`, and the customer leaves the queue.
- `12:02`: The same customer rejoins the queue and gets called again—their new pickup window should stay valid until `12:12`.
- `12:10`: Only **8 minutes** into the second call, the old `12:00` callback fires. Because it checks only `customer_id` and not the specific `call_id`, it cancels the active reservation early.

When the author session reviews its own patch, it assumes one active timer per customer and approves the diff. Pasting the author’s explanation into a second chat window often transfers that same assumption to the reviewer.

The review harness ([`relay/skill/review_en.md`](projects/multi-agent-handoff/relay/skill/review_en.md)) prevents this by physically isolating the review contexts:

![How per-client startup rules, two isolated review sessions, and the local file bus fit together](docs/assets/architecture-overview.svg)

1. **Freeze the code change & original request**: The coding session stops editing and hands off a fixed candidate version; the coordinator passes the user’s original wording and constraints while stripping author self-reviews, historical answers, and coordinator guesses before first judgment.
2. **Dispatch to two fresh read-only review sessions**:
   - **Two-stage black-box session (`blackbox`)**: checks 12 universal observable behaviors first (full bank in [`review_cases_en.json`](projects/multi-agent-handoff/relay/review_cases_en.json): uncovered scope, final user-visible step, adjacent boundary safety, retry recovery conditions, product-vs-simulation error separation, etc.); only after all 12 items are answered does the queue unlock historical regression cases from this project (so old bug lists do not narrow the initial check).
   - **Zero-rubric adversarial session (`reverse`)**: receives only the original goal, constraints, and frozen code—no checklist and no author commentary—to trace reachable real-world failure scenarios.
3. **Block on omitted items & retest independently**: If any required check is left unanswered (even if mentioned in passing inside another answer), the queue holds progression (tested in [`test_review.py`](projects/multi-agent-handoff/relay/test_review.py)). After fixes, an independent test session verifies both stale-timer isolation and normal 10-minute expiry.

---

## 3. Automated macOS Handoffs & Pulse Status Panel

If you run Codex Desktop, Claude Code CLI, Antigravity (Gemini), and DeepSeek Harness together on one Mac, `projects/multi-agent-handoff` removes manual window-switching and copy-pasting:

- **Automated local file routing & session wakeup**: Task briefs, SHA-256 read receipts, review reports, and decisions are written as plain local files while client adapters wake the target session to read the brief and reply in place.
- **Clear separation between “opened” and “verified”**: The optional `Pulse` panel polls local files every 5 seconds to show whether each task was **sent, read, answered in full, decided, or independently retested**—making stalled or incomplete reviews immediately visible.

[![Pulse panel tracking local task dispatch, read receipts, and isolated review completion](docs/assets/multi-agent-pulse-demo.gif)](docs/assets/multi-agent-pulse-demo.mp4)

<p align="center">
  <a href="docs/assets/multi-agent-pulse-demo.mp4">1600×900 MP4</a> · <a href="projects/multi-agent-handoff/README_en.md">macOS setup &amp; isolated temp-dir demo</a> · <a href="projects/multi-agent-handoff/pulse/README_en.md">Pulse build &amp; configuration</a>
</p>

### What Is Inside the Repository

```text
.
├── skills/multi-agent-handoff/SKILL.md          # Self-contained split-session review (12 checks + adversarial) skill
├── projects/multi-agent-handoff/
│   ├── rules/
│   │   ├── team.md / team_en.md                 # Multi-client collaboration rules (split dev/test IDs, lossless briefs)
│   │   ├── personal/{codex,claude,gemini,deepseek}/  # Standalone personal engineering rules per client
│   │   └── {codex,claude,gemini,deepseek}/      # Per-client startup rules for multi-session handoffs
│   ├── relay/
│   │   ├── relay.py / handoff_queue.py / review_stage.py / install_local.py  # File bus, review state machine & macOS installer
│   │   ├── review_cases.json / review_cases_en.json  # 12 universal observable black-box check definitions (ZH / EN)
│   │   └── test_*.py / test_deepseek_desktop.mjs     # 68 Python stdlib unit tests + 3 Node client-adapter tests
│   └── pulse/                                   # 5-second polling Pulse status panel source & build script
└── scripts/media/render.mjs                     # Deterministic code renderer for the repo's MP4s, GIFs & SVGs
```

---

## Scope & Known Limitations

- **Rules work anywhere; automated window bus is macOS-only**: Everything under `rules/` and `skills/` is plain Markdown usable on Linux, Windows, or macOS. Automated window wakeup and background workers in `relay/install_local.py` depend on **macOS** (`launchd`, local Unix domain sockets, and local client session directories).
- **Offline tests verify queue mechanics, not LLM intelligence**: Running the 71 offline tests below validates file locking, routing, read receipts, and hold-on-missing-answer review gating in temporary directories using synthetic fixtures (no network or API keys required). It does **not** evaluate live model quality:
  ```sh
  python3 -B -m unittest discover -s projects/multi-agent-handoff/relay
  node --test projects/multi-agent-handoff/relay/test_deepseek_desktop.mjs
  ```
- **Back up client configs before live installation**: Running `install_local.py` writes startup rule blocks, hooks, a CLI wrapper, and three `launchd` workers across `~/.codex`, `~/.claude`, `~/.gemini`, `~/.dsh`, and `~/Library/LaunchAgents`. Back up those folders and test in a separate macOS user account first; model logins and quotas stay managed by each native client.
- **License**: [MIT License](LICENSE).
