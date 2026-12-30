<p align="center">
  <b>English</b> · <a href="README.zh-CN.md">简体中文</a> · <a href="#four-models-four-tailored-rule-sets">4-Agent Rules</a> · <a href="#why-good-rules-alone-arent-enough-dual-blind-review">Dual Blind Review</a> · <a href="#zero-clipboard-local-bus--live-pulse-monitor">Local Bus &amp; Pulse</a> · <a href="projects/multi-agent-handoff/README_en.md">macOS Setup</a>
</p>

# Agentic Coding Workflow

**Tame each coding agent’s bad habits first—then run four frontier models as a real engineering team.**

[![Agent Rules](https://img.shields.io/badge/tailored_rules-Codex_·_Claude_·_Gemini_·_DeepSeek-1B1E31?style=flat-square)](#four-models-four-tailored-rule-sets) [![Blind Review](https://img.shields.io/badge/dual_blind_review-zero_spoilers-183C28?style=flat-square)](#why-good-rules-alone-arent-enough-dual-blind-review) [![Pulse](https://img.shields.io/badge/Pulse-local_bus_&_5s_monitor-1F2E3D?style=flat-square)](#zero-clipboard-local-bus--live-pulse-monitor) [![License](https://img.shields.io/badge/license-MIT-2A3348?style=flat-square)](LICENSE)

Serious AI-assisted software engineering usually breaks down in two places:
1. **Unchecked single-agent habits**: Left to generic prompts, coding agents patch on top of broken premises, over-engineer non-bottlenecks, remove existing locks without checking what they protect, and declare `"Fixed!"` from green mock tests while production crashes.
2. **Same-session self-review**: Asking the session that wrote a bug to review its own diff guarantees shared blind spots—and manually copy-pasting between chat windows leaks the author’s framing right into the reviewer.

This repository open-sources three battle-tested layers forged in daily production work. **Adopt just one layer in 30 seconds, or run the whole stack together:**

| Your setup | How to use it right now (30 s) |
| --- | --- |
| **Using a single coding agent** (Codex, Claude Code, Gemini, or DeepSeek) | Copy the model-specific **`AGENTS.md` / `CLAUDE.md` personal working rules** below—tailored to each model’s real strengths and failure modes. Zero dependencies. |
| **Want isolated code review** in your existing editor / CLI | Run `npx skills add MagicKidd/agentic-coding-workflow` to install the portable layered blind-review skill ([`SKILL.md`](skills/multi-agent-handoff/SKILL.md)). |
| **Running multiple agents on one Mac** (no more clipboard relays) | Connect native desktop/CLI sessions over the local filesystem bus + 5-second **Pulse** monitor—or test the full dual-blind queue offline in 10 s with Python 3.11 stdlib only:<br>`git clone --depth 1 https://github.com/MagicKidd/agentic-coding-workflow.git && python3 -B -m unittest -v -s agentic-coding-workflow/projects/multi-agent-handoff/relay -p "test_review.py"` |

[![Don't let the AI that wrote the bug grade its own diff: same-session self-review vs 4-agent rules and isolated dual blind review.](docs/assets/hero-workflow-demo.gif)](docs/assets/hero-workflow-demo.mp4)

<p align="center">
  <a href="docs/assets/hero-workflow-demo.mp4">Watch 1600×900 HD video</a> · <a href="projects/multi-agent-handoff/rules/README_en.md">Rule loading guide</a> · <a href="projects/multi-agent-handoff/relay/test_review.py">Offline blind-queue test source</a>
</p>

---

## Four Models, Four Tailored Rule Sets

Pasting a generic *"act like a senior engineer"* prompt into every client wastes what makes frontier models different. Each model has distinct cognitive strengths—and distinct bad habits under pressure.

These startup rules assign each model to its natural long board while mechanically blocking its most common failure modes. Every rule file works **standalone with zero extra tooling**:

![Four frontier models with tailored startup rules: 3D Mai (Codex Lead Builder), Opus (Claude Blind Architect), Dabai (Gemini Coordinator & UX Sim), and hope (DeepSeek Honest Auditor).](docs/assets/four-agent-rules.svg)

```sh
# Drop the tailored rule file for your coding agent straight into any repo (or click the links below to read online):
curl -fsSL https://raw.githubusercontent.com/MagicKidd/agentic-coding-workflow/master/projects/multi-agent-handoff/rules/personal/codex/AGENTS_en.md -o AGENTS.md
curl -fsSL https://raw.githubusercontent.com/MagicKidd/agentic-coding-workflow/master/projects/multi-agent-handoff/rules/personal/claude/CLAUDE_en.md -o CLAUDE.md
```

| Agent & Client | Team Role (Long Board) | Bad Habits Blocked by Its Tailored Rules | Read / Grab |
| --- | --- | --- | --- |
| **Mai · Codex**<br>OpenAI models | **Lead Builder & Complex Architecture**<br>Owns heavy system design and mainline implementation | • **Minimum complete solution**: delete, merge, or reuse before adding abstractions; gladly trade a `1–2%` local theoretical edge for simpler code and load headroom, and stop once targets are met<br>• **Understand safeguards before touching them**: trace what an existing lock, guard, or default protects and back up configs before editing<br>• **Two mandatory pre-delivery checks**: ① *Engineering Cybernetics* (can a transient fault permanently wedge the system without self-recovery?) ② *First Principles* (real production risk or test-fixture illusion?) | [Personal `AGENTS_en.md`](projects/multi-agent-handoff/rules/personal/codex/AGENTS_en.md)<br>[Project Startup](projects/multi-agent-handoff/rules/codex/AGENTS_en.md) |
| **Opus · Claude Code**<br>Claude Opus | **Principal Architect & Zero-Spoiler Challenger**<br>Saves high-cost reasoning quota for critical design gates & adversarial review | • **Protect quota from grunt work**: work directly in the main session; never burn Opus tokens refactoring healthy, unrelated code (flag adjacent ideas in one sentence for the user)<br>• **Push back on broken premises upfront**: challenge shaky assumptions or over-engineered interfaces *before* writing code and propose a simpler path (with an idiomatic LA-English architect voice in team handoffs)<br>• **Reachable counterexamples over style nitpicks**: read direct callers and hidden invariants first; prove the failure is reachable and outweighs fix risk—never block on style preferences | [Personal `CLAUDE_en.md`](projects/multi-agent-handoff/rules/personal/claude/CLAUDE_en.md)<br>[Project Startup](projects/multi-agent-handoff/rules/claude/CLAUDE_en.md) |
| **Dabai · Gemini**<br>+ **Xiaobai** (UX Sim)<br>Antigravity | **Coordinator, Cross-Layer Debugger & UX Simulator**<br>Guards user intent and spawns fresh read-only UX simulation windows | • **Bold cross-layer hypotheses, primary-source proof**: hunt omitted config fields that default to enabled, silent middleware/hooks, and port/lock contention—confirm on the active call path before blaming<br>• **Self-check locally before asking**: scan every question before replying; verify anything checkable in code, configs, or logs yourself and save questions strictly for real trade-offs & approvals<br>• **Lossless handoffs + isolated Xiaobai UX**: preserve verbatim user intent alongside technical specs, spawn zero-spoiler read-only UX simulation threads, and log verified `channel · model · effort` per task | [Personal `engineering-habits_en.md`](projects/multi-agent-handoff/rules/personal/gemini/engineering-habits_en.md)<br>[Project Startup](projects/multi-agent-handoff/rules/gemini/engineering_en.md) |
| **hope · DeepSeek**<br>DeepSeek Harness | **Honest Auditor & Scoped Verifier**<br>Executes explicitly assigned audits, rule checks & gap-hunting (reviewed by Codex) | • **Radical honesty—dare to leave blanks**: tag every key claim by evidence tier (`measured / receipt / self-reported / inferred`); say "unknown" and mark `unverified` instead of guessing<br>• **Zero invented nitpicks**: catch every real gap, but when code is clean, say it is clean—keep extra ideas under `non-blocking` instead of manufacturing issues<br>• **Controlled handoff & strict folder fence**: never wander outside the assigned directory just to clear question marks; outputs pass Codex review before sign-off | [Personal `AGENTS_en.md`](projects/multi-agent-handoff/rules/personal/deepseek/AGENTS_en.md)<br>[Project Startup](projects/multi-agent-handoff/rules/deepseek/AGENTS_en.md) |

All four agents also share one cross-team engineering contract—[**Shared Team Rules (`team_en.md`)**](projects/multi-agent-handoff/rules/team_en.md)—enforcing three non-negotiable laws:
- **First Principles + Engineering Cybernetics**: Step back when details tangle; get the end-to-end loop running under real constraints first, focus strictly on the true bottleneck, and stop micro-tuning once target + headroom are met.
- **Separate Doing from Speaking**: Keep code, docs, and cross-agent handoffs crisp—state only verified facts as settled, label suggestions as *proposals*, and mark missing thresholds *TBD*—while keeping human chat direct and plain.
- **Five Evidence Tiers (Never Upgrade Low-Tier Proof)**: Report `static → fixture/offline → live service/model → device/field → real human acceptance` separately. Passing offline unit tests never counts as live or device sign-off.

---

## Why Good Rules Alone Aren’t Enough: Dual Blind Review

Even with strict rules, **an AI reviewing its own diff inside the same context window inherits its own blind spots**.

Take a deceptively simple requirement that routinely breaks in production: *“Give each customer ten minutes to pick up their order after we call their number.”*

| Time | Real user sequence | Why same-session self-review rubber-stamps the bug |
| --- | --- | --- |
| `12:00` | Customer is called first, then leaves the queue | Author session keys a `12:10` expiry callback by `customer_id` and self-checks: *"10-minute timer works."* |
| `12:02` | Same customer rejoins and gets called again | New pickup window should stay valid until `12:12`—but the author session silently assumed one active timer per customer |
| `12:10` | Only **8 minutes** into the second call | Stale `12:00` callback fires without checking `call_id` and cancels the active reservation early |

Catching assumptions the author never thought to test requires **physical context isolation**, not longer self-review prompts:

![Four tailored agent rule sets feed a frozen candidate into two isolated blind-review rooms, tracked by local file receipts and Pulse.](docs/assets/architecture-overview.svg)

1. **Freeze candidate & verbatim user intent**: The builder (Codex) delivers an immutable snapshot while the coordinator (Gemini) locks the user’s original wording and approval limits—no moving targets mid-review.
2. **Two fresh isolated read-only sessions**:
   - **02A Black-box reviewer (anti-regression without rubric tunnel vision)**: Must answer all 12 universal observable checks first; only after submitting that pass does the queue unlock matching historical project bug cases.
   - **02B Zero-spoiler challenger (assumption hunter)**: Receives *only* original intent, constraints, and the frozen candidate—zero checklists, zero author rationale, zero coordinator hints—and hunts reachable production counterexamples.
3. **Hold-on-missing-answer gate & independent retest**: Even if one answer casually mentions another check’s ID, follow-up stages stay locked until every required item is explicitly answered (verified in [`test_review.py`](projects/multi-agent-handoff/relay/test_review.py)). Fixes close only after independent retests prove both stale-timer isolation and normal 10-minute expiry.

---

## Zero-Clipboard Local Bus & Live Pulse Monitor

When you run Codex Desktop, Claude Code CLI, Antigravity (Gemini), and DeepSeek Harness side by side on one Mac, acting as a human clipboard router is slow—and accidentally pasting an agent’s commentary contaminates independent review.

`projects/multi-agent-handoff` links native sessions through a **zero-cloud local filesystem bus** paired with **Pulse**, a live status board polling disk state every five seconds so `sent`, `read`, `replied`, `decided`, and `independently verified` never blur together.

[![Pulse monitor tracking local file handoff, read receipts, isolated blind review and evidence replies.](docs/assets/multi-agent-pulse-demo.gif)](docs/assets/multi-agent-pulse-demo.mp4)

<p align="center">
  <a href="docs/assets/multi-agent-pulse-demo.mp4">Watch 1600×900 HD video</a> · <a href="projects/multi-agent-handoff/README_en.md">macOS local bus setup</a> · <a href="projects/multi-agent-handoff/pulse/README_en.md">Pulse monitor guide</a>
</p>

| What you want to explore | Start here |
| --- | --- |
| Copy standalone `AGENTS.md` / `CLAUDE.md` files or the shared team contract | [4-Model Personal Working Principles & Startup Rules](projects/multi-agent-handoff/rules/README_en.md) |
| Dispatch blind reviews, collect reports, or resume timed-out rounds | [Layered Review CLI (`review launch` / `review collect`)](projects/multi-agent-handoff/relay/skill/review_en.md) |
| Wire up native Codex, Claude Code, Gemini & DeepSeek sessions on macOS | [Local Bus Architecture, Setup & Config Scope](projects/multi-agent-handoff/README_en.md) |
| Monitor multi-agent progress and pending review receipts every 5 seconds | [Optional Pulse Sidebar & Global Monitor](projects/multi-agent-handoff/pulse/README_en.md) |

<details>
<summary>Full offline test suite, privacy boundaries, config backups and license</summary>

- **Run all 68 offline tests locally** (Python 3.11+ and Node.js 22, zero API keys or external services):
  ```sh
  python3 -B -m unittest discover -s projects/multi-agent-handoff/relay
  node --test projects/multi-agent-handoff/relay/test_deepseek_desktop.mjs
  ```
- **Privacy & dispatch boundaries**: Normal chat never dispatches background tasks, and the relay never scans unapproved chat history. Credentials, login state, and private memory stay in their originating clients.
- **Back up before live wiring**: Before running `install_local.py` against live desktop/CLI clients, test in a throwaway account and back up `~/.codex`, `~/.claude`, `~/.gemini`, `~/.dsh`, and `~/Library/LaunchAgents`.
- Released under the [MIT License](LICENSE). All videos, GIFs, and vector diagrams are deterministically rendered from code via [`scripts/media/render.mjs`](scripts/media/render.mjs).

</details>
