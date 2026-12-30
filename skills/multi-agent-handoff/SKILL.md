---
name: multi-agent-handoff
description: Layered multi-agent code review (black-box regression checks + zero-spoiler adversarial challenger) and filesystem-backed session handoffs for Claude Code, Codex, Gemini, and DeepSeek.
---

# Multi-agent handoff

Use these steps for an authorized assignment or recheck. Ordinary discussion
does not authorize dispatch. Installing this guide does not install a relay.

1. **Freeze the brief.** Check the latest corrections, original request, design
   rationale, permissions and candidate version. Keep quotations in the original
   language and write execution instructions in English. Share only approved
   evidence. Verify project and recipient identities before sending.
2. **Separate the sessions.** Use two fresh read-only sessions, independent of
   the author and coordinator. Give both the same candidate and goal. Launch
   once from the original coordinator with the documented JSON input.
3. **Check observable outcomes.** The black-box reviewer answers all 12 shared
   checks with evidence and normal controls. Send matching project cases to
   that same session only after its first report is complete.
4. **Challenge the assumptions.** In parallel, withhold both question banks,
   expected answers and other verdicts from the challenger. Ask for a reachable
   failure, existing protections and the effect on a user. Mark uncertainty.
5. **Decide and verify.** Read original replies and check evidence. A read
   receipt alone proves only that the brief was opened. Resume interrupted
   collection using the same IDs. Record the decision, remaining gaps and
   independent retest. Reopen changed evidence in a fresh round. Never infer
   approval to publish.

See the [setup and client requirements](https://github.com/MagicKidd/agentic-coding-workflow/blob/HEAD/projects/multi-agent-handoff/README_en.md),
[handoff guide](https://github.com/MagicKidd/agentic-coding-workflow/blob/HEAD/projects/multi-agent-handoff/relay/skill/SKILL_en.md),
[review commands and JSON fields](https://github.com/MagicKidd/agentic-coding-workflow/blob/HEAD/projects/multi-agent-handoff/relay/skill/review_en.md)
and [team rules](https://github.com/MagicKidd/agentic-coding-workflow/blob/HEAD/projects/multi-agent-handoff/rules/team_en.md).
