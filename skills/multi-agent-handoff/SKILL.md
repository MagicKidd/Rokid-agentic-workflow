---
name: multi-agent-handoff
description: Split-session code review (12 shared black-box checks + zero-rubric adversarial review) and filesystem-backed session handoffs for Claude Code, Codex, Gemini, and DeepSeek.
---

# Multi-agent handoff

Use these steps for an authorized assignment or recheck. Ordinary discussion
does not authorize dispatch. Installing this guide does not install a relay;
you can run the two review passes manually in two fresh read-only sessions or
automate dispatch on macOS via `projects/multi-agent-handoff/relay`.

1. **Freeze the brief.** Check the latest corrections, original request, design
   rationale, permissions and candidate version. Keep quotations in the original
   language and write execution instructions in English. Share only approved
   evidence. Verify project and recipient identities before sending.
2. **Separate the sessions.** Use two fresh read-only sessions, independent of
   the author and coordinator (and ensure development and testing never share a
   session ID). Give both the same frozen candidate and original goal, without
   author self-justifications or coordinator guesses.
3. **Pass A — Two-stage black-box check (`blackbox`).** Evaluate all 12 shared
   observable checks below with evidence and normal controls before unlocking
   any project-specific historical regression cases:
   - `[scope]` Compare each promised outcome with what was delivered; state uncovered gaps explicitly.
   - `[result]` Check the final user-observable step after intermediate success (e.g. reopen/reload, concurrent issue).
   - `[boundary]` Vary one condition and verify adjacent existing behavior stays intact.
   - `[ownership]` Check existing component responsibilities and real entry points before adding new components.
   - `[burden]` Verify contributors/users are only asked for fields genuinely needed for the decision.
   - `[tradeoff]` Evaluate visible user gains and losses of a local adjustment versus a global change.
   - `[coverage]` Test alternate entry points, containers, or older versions before claiming universal coverage.
   - `[dependency]` Trace one real input end-to-end (origin, receiver, timing) to confirm this version gets required data.
   - `[recovery]` Identify what actually changes before a retry so incomplete requests do not loop forever.
   - `[attribution]` Compare against a control without the extra step before crediting an improvement.
   - `[measurement]` Separate product defects from test-clock, fixture, or simulation errors.
   - `[cost]` Prefer the least costly evidence that answers the question; inspect rendered views for UI judgments.
4. **Pass B — Zero-rubric adversarial review (`reverse`).** In parallel,
   withhold both question banks, expected answers and other verdicts from the
   second fresh session. Ask it to trace reachable failure scenarios from real
   callers, check whether existing protections hold, and state user impact and
   uncertainty—without demanding rework over code-style preferences.
5. **Decide and verify.** Read original replies and check evidence. A read
   receipt alone proves only that the brief was opened. Resume interrupted
   collection using the same IDs. Record the decision, remaining gaps and
   independent retest. Reopen changed evidence in a fresh round. Never infer
   approval to publish.

See the [12 shared black-box check definitions (`review_cases_en.json`)](https://github.com/MagicKidd/agentic-coding-workflow/blob/HEAD/projects/multi-agent-handoff/relay/review_cases_en.json),
[setup and client requirements](https://github.com/MagicKidd/agentic-coding-workflow/blob/HEAD/projects/multi-agent-handoff/README_en.md),
[handoff guide](https://github.com/MagicKidd/agentic-coding-workflow/blob/HEAD/projects/multi-agent-handoff/relay/skill/SKILL_en.md),
[review commands and JSON fields](https://github.com/MagicKidd/agentic-coding-workflow/blob/HEAD/projects/multi-agent-handoff/relay/skill/review_en.md)
and [team rules](https://github.com/MagicKidd/agentic-coding-workflow/blob/HEAD/projects/multi-agent-handoff/rules/team_en.md).
