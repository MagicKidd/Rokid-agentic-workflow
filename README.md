<p align="center">
  <b>English</b> · <a href="README.zh-CN.md">简体中文</a> · <a href="https://magickidd.github.io/agentic-coding-workflow/">Live Interactive Page</a> · <a href="projects/multi-agent-handoff/README_en.md">Local Setup</a> · <a href="projects/multi-agent-handoff/rules/team_en.md">Team Rules</a> · <a href="projects/multi-agent-handoff/relay/skill/review_en.md">Review CLI</a>
</p>

# Don't let the AI that wrote the bug grade its own homework.

**Agentic Coding Workflow** connects Codex, Claude Code, Gemini (Antigravity) and DeepSeek Harness on one Mac. Hand off a fixed version over a local file relay, get two independent code reviews and follow the replies in Pulse.

![Four clients](https://img.shields.io/badge/clients-4-6BFF4F?style=flat-square)
![Offline demo](https://img.shields.io/badge/offline_demo-no_API_keys-6BFF4F?style=flat-square)
![Pulse](https://img.shields.io/badge/Pulse-live_monitor-6BFF4F?style=flat-square)
[![MIT](https://img.shields.io/badge/license-MIT-6BFF4F?style=flat-square)](LICENSE)

![A stale timer cuts two minutes off a pickup window. Two fresh sessions trace it to the call ID.](docs/assets/hero-workflow-demo.gif)

[Watch in HD](docs/assets/hero-workflow-demo.mp4) · [Try the interactive story](https://magickidd.github.io/agentic-coding-workflow/) · [Download the offline page](docs/index.html)

## Try in 10 Seconds — Zero API Keys, Zero Global Changes

<table><tr><th>Run the queue demo · Python 3.11+</th><th>Optional · Add the skill</th></tr>
<tr><td valign="top">

```sh
git clone --depth 1 https://github.com/MagicKidd/agentic-coding-workflow.git
cd agentic-coding-workflow/projects/multi-agent-handoff/relay
python3 -B -m unittest -v test_review
```

Look for two tests and <code>OK</code>. Once cloned, the demo runs offline in a temporary directory.

</td><td valign="top">

```sh
npx skills add MagicKidd/agentic-coding-workflow
```

Choose where to install the [review guide](skills/multi-agent-handoff/SKILL.md). This separate step uses Node.js and writes skill files. The relay has its own installer.

</td></tr></table>

The [walkthrough](projects/multi-agent-handoff/relay/test_review.py) uses a real local queue and simulated reviewers. One test dispatches both reviews, collects the project answer and records a decision. The other skips an answer. Mentioning its ID elsewhere still leaves the next round of questions on hold.

## The 2-Minute Stale Timer Trap

“Give everyone ten minutes after we call their number.” A timer per customer sounds reasonable. Now let the same person leave and rejoin.

![Self-review misses a stale timer. Separate reviewers challenge what the timer identifies.](docs/assets/yysb-before-after.jpg)

| Time | What happened | What the timer sees |
|---|---|---|
| 12:00 | First call, then the customer leaves | An old callback is due at 12:10 |
| 12:02 | Same customer, new call | Pickup should stay open until 12:12 |
| 12:10 | The old callback runs | Matching only the customer cancels pickup after eight minutes |

Check the **call ID** before expiring a reservation. An independent tester should try both paths. An old callback must leave the new reservation alone. A single visit must still expire after ten minutes. The story illustrates a review finding. The demo exercises the handoff.

## One Candidate, Two Independent Verdicts

![Freeze one version, separate the reviews and verify the original replies.](docs/assets/yysb-mechanism-flow.jpg)

1. **Black-box reviewer.** Answer all 12 shared checks against observable behavior. Only after a complete first report does the same session receive relevant past failures for this project, task and stage.
2. **Zero-spoiler challenger.** Start in parallel with the approved goal, rationale, constraints and candidate. Neither question bank, the author's assessment, the coordinator's guesses nor the other report is shared. Show a reachable failure and what a user would see.
3. **Coordinator.** Read both originals. If the code already checks the call ID, cite that evidence and keep it. Otherwise identify the smallest retest that settles the question. Save verified cases for future reviews.

## Local 4-Agent Bus & Live Pulse Monitor

![Illustrated Pulse handoff with four clients and a separate black-box reviewer role.](docs/assets/multi-agent-pulse-demo.gif)

[Watch the illustrated flow in HD](docs/assets/multi-agent-pulse-demo.mp4) · Pulse reads local state every five seconds. The fifth portrait represents a review role. A progress ring alone cannot prove a fix.

| From the demo to daily work | Start here |
|---|---|
| Keep your tools and adopt the method | [Shared rules and four personal working guides](projects/multi-agent-handoff/rules/README_en.md) |
| Connect the clients | [macOS setup and configuration changes](projects/multi-agent-handoff/README_en.md) |
| Dispatch, collect and resume | [Review CLI and inputs](projects/multi-agent-handoff/relay/skill/review_en.md) |
| Track outstanding replies | [Optional Pulse dashboard](projects/multi-agent-handoff/pulse/README_en.md) |

<details>
<summary>What the demo proves, how to resume and what to back up</summary>

**Sent → read → complete reports → recorded decision → independent verification.** Each step needs its own evidence. Live services, devices and user experience require separate checks.

For an approved job, the coordinator checks corrections and permissions, preserves the original wording and intent, and prepares English instructions for two fresh sessions. Share only approved evidence. Ordinary discussion sends nothing. The relay does not scan chat history.

Use a bounded foreground wait with <code>review launch</code>. After an interruption, use <code>review collect</code> with the original round IDs. Preserve the first reports and reopen affected checks in a fresh round if evidence changes.

Before live setup, use a test account and back up client settings. The installer writes user rules, hooks, a CLI, launchd workers and an Antigravity sidecar. Check a small authorized handoff before relying on delivery.

[MIT license](LICENSE) · [Media rendering](scripts/media/)

</details>
