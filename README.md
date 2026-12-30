<p align="center">
  <b>English</b> · <a href="README.zh-CN.md">简体中文</a> · <a href="projects/multi-agent-handoff/README_en.md">Local Setup</a> · <a href="projects/multi-agent-handoff/rules/team_en.md">Team Rules</a> · <a href="projects/multi-agent-handoff/relay/skill/review_en.md">Review CLI</a> · <a href="projects/multi-agent-handoff/pulse/README_en.md">Pulse Monitor</a>
</p>

# Agentic Coding Workflow

**Freeze the patch. Separate the reviews. Verify every decision on local files.**

[![Clients](https://img.shields.io/badge/Codex_·_Claude_Code_·_Gemini_·_DeepSeek-1B1E31?style=flat-square)](#quick-try) [![Walkthrough](https://img.shields.io/badge/offline_demo-zero_API_keys-183C28?style=flat-square)](#quick-try) [![Pulse](https://img.shields.io/badge/Pulse-5s_live_monitor-1F2E3D?style=flat-square)](#pulse) [![License](https://img.shields.io/badge/license-MIT-2A3348?style=flat-square)](LICENSE)

[![A stale 12:10 timer cancels a valid 12:12 pickup. Compare same-session self-review with isolated dual blind review.](docs/assets/hero-workflow-demo.gif)](docs/assets/hero-workflow-demo.mp4)

[HD video](docs/assets/hero-workflow-demo.mp4) · [Offline queue test](projects/multi-agent-handoff/relay/test_review.py) · [Agent skill](skills/multi-agent-handoff/SKILL.md)

The left panel shows what happens when the session that wrote a patch reviews its own diff. On the right, one frozen candidate goes to two fresh isolated sessions—a two-stage black-box check and a zero-spoiler adversarial challenger—while local file receipts track what was sent, read, replied and verified.

## Quick try

Run the complete dual-review queue locally with Python 3.11+ standard library only—no model accounts, desktop clients or background services needed—or add the review guide as a portable agent skill.

| Run the offline review queue (10 s) | Add the portable workflow skill |
| --- | --- |
| `git clone --depth 1 https://github.com/MagicKidd/agentic-coding-workflow.git && python3 -B -m unittest -v -s agentic-coding-workflow/projects/multi-agent-handoff/relay -p "test_review.py"` | `npx skills add MagicKidd/agentic-coding-workflow` |
| Runs real local queue storage & synthetic reviewers (`2/2 OK`) | Installs [`skills/multi-agent-handoff/SKILL.md`](skills/multi-agent-handoff/SKILL.md) |

In [`test_review.py`](projects/multi-agent-handoff/relay/test_review.py), the first test dispatches both isolated reviews, collects the shared pass, unlocks the matching project regression case and records the decision. The second deliberately omits one check—even if another answer mentions its ID, the follow-up stage stays gated until the missing answer arrives.

## Why separate the sessions?

| Failure mode | Same-session or copy-paste review | Isolated multi-agent handoff |
| --- | --- | --- |
| Shared blind spot | Author framing leaks into the check | Fresh sessions receive only approved intent, limits and the frozen candidate. |
| Rubric gaming | Seeing past bugs narrows attention | Black-box checks run all 12 shared items first before unlocking project cases; the challenger never sees either bank. |
| “Read” mistaken for “done” | No boundary between opening and verifying | Separate file receipts for `sent`, `read`, `replied`, recorded decision and independent retest. |

![Freeze candidate and original intent, run black-box and zero-spoiler challenger sessions apart, and track local receipts in Pulse.](docs/assets/architecture-overview.svg)

## Worked case: where the two minutes went

> “Give each customer ten minutes to pick up their order after we call their number.”

| Time | Customer action | Timer keyed only by `customer_id` |
| --- | --- | --- |
| `12:00` | Gets called first, then leaves | Schedules expiry callback at `12:10` |
| `12:02` | Rejoins and gets called again | New pickup window should stay valid until `12:12` |
| `12:10` | Only 8 minutes into the second call | Stale `12:10` callback cancels the active reservation early |

Checking `call_id` before expiring a reservation fixes the collision, and an independent retest verifies both that stale callbacks ignore newer calls and that a single visit still expires after ten minutes.

## Pulse

### Local 4-Agent Handoff Bus & Live Monitor

Keep Codex, Claude Code, Gemini (Antigravity) and DeepSeek Harness in their native sessions on one Mac. A filesystem-backed bus links each request, cryptographic read receipt and reply on disk while **Pulse** polls local state every five seconds.

[![Pulse monitor tracking local file handoff, read receipts, isolated blind review and evidence replies.](docs/assets/multi-agent-pulse-demo.gif)](docs/assets/multi-agent-pulse-demo.mp4)

[HD video](docs/assets/multi-agent-pulse-demo.mp4) · [macOS setup & Python / Node tests](projects/multi-agent-handoff/README_en.md) · [Pulse setup](projects/multi-agent-handoff/pulse/README_en.md)

| Goal | Start here |
| --- | --- |
| Adopt the review discipline with your own tools | [Shared team contract & 4 personal working guides](projects/multi-agent-handoff/rules/README_en.md) |
| Connect native Codex, Claude Code, Gemini & DeepSeek windows | [Local macOS bus setup & configuration scope](projects/multi-agent-handoff/README_en.md) |
| Launch reviews, collect replies & resume interrupted rounds | [Layered review CLI (`review launch` / `review collect`)](projects/multi-agent-handoff/relay/skill/review_en.md) |
| Track multi-session progress & missing reports | [Optional Pulse sidebar & global monitor](projects/multi-agent-handoff/pulse/README_en.md) |

<details>
<summary>Verification boundaries, resuming interrupted rounds, backups and license</summary>

- **Sent → read → complete reports → recorded decision → independent test.** Each step requires its own receipt. Live services, hardware devices and real user experience still require dedicated verification.
- Ordinary chat never dispatches tasks in the background, and the relay never scans conversation history. The coordinator preserves the user's original wording and rationale while writing execution briefs in English.
- Use `review launch` for a bounded foreground wait, or `review collect` with the original request IDs to resume after a timeout. When new evidence changes a check, preserve prior reports and open a fresh round for affected work.
- Run the full offline test suite locally with Python 3.11+ and Node.js 22:
  ```sh
  python3 -B -m unittest discover -s projects/multi-agent-handoff/relay
  node --test projects/multi-agent-handoff/relay/test_deepseek_desktop.mjs
  ```
- Before connecting live desktop clients via `install_local.py`, use a test account and back up existing client settings (`~/.codex`, `~/.claude`, `~/.gemini`, `~/.dsh`, and `~/Library/LaunchAgents`).
- Released under the [MIT License](LICENSE). Media assets are deterministically rendered via [`scripts/media/render.mjs`](scripts/media/render.mjs).

</details>
