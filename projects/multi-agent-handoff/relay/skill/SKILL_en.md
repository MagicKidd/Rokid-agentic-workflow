---
name: four-agent-handoff
description: Deliver authorized requests and receipts between native project sessions on a local collaboration bus.
---

# Project collaboration

Use the project board at `~/Documents/AgentCollab/<project>/BOARD.md`. Read the topic in `topics/<topic>/THREAD.md`. The project registry stores each native session, title, directory and default route.

Send a request from the actual project session with `agent-handoff send --from <role> --to <role> --topic <topic> --body 'complete authorized request'`. Use `--file` for an approved Markdown body and `--to-session` for an exact recipient. A one-time handoff authorizes one delivery. Ongoing coordination requires the corresponding authority. Only assign DeepSeek on explicit request and obtain independent review.

Use `bind --title 'title'` from the relevant session to set its default. Create a native session with `new-window --project <project> --role <role> --client-cwd <dir> --title 'title'`. Pass a compatible `--model` and `--effort` for Codex or Claude when needed. The project registry retains the selection. Creating a window changes that role's default route. Check other active work before using the new default.

Prefer desktop-visible Codex sessions. The creation entry point uses the official app server. Use a CLI Codex session only when explicitly authorized. Use Claude Code CLI for the Claude role. For CLI sessions, send the initial task first, then open `agent-handoff-terminal --project <project> --session <id> --mode watch`. The launcher verifies the canonical registry and project roots. Watch mode is read-only. Interactive takeover or explicit resume requires an idle target and the dispatch and turn locks. Preserve the launcher's `--no-daemon` handling. If desktop launch fails, report the error and use the same supervised terminal entry point.

Recipients read the original with `read <message-id>` and reply with `reply <message-id> --from <role> --summary 'conclusion' --body 'complete reply'`. Use `--file` or an approved Markdown artifact for long replies. Formal review requires the exact version as summary and the full report in the body. Read-only notifications need only a read. Receiving a reply grants no authority to forward it. For an offline session inspect its inbox. Retry a request with the original stable ID.

Discuss mode supports isolated read-only review through source/list/glob/grep and hides other first-round reviews. Work mode permits authorized project actions. Only work turns can enter a busy desktop Codex queue; keep isolated discuss reviews in a suitable independent session. Specify subsequent rounds explicitly. Additional rounds above three or more than 24 requests on a topic need an extension reason.

DeepSeek uses the native project, bind, send, inbox, read, reply and status tools. Claude's foreground hook reports replies. For uncertain delivery query status by the original ID. Isolate an interrupted turn only after verifying its original process has exited.

## Review at formal handoff

**All models and agents, across all spoken and written channels.** Never save words or tokens at the expense of meaning. This covers requests, replies, clarifications, challenges, reviews, status updates, corrections and handoffs. Preserve the authorized original and the rationale the speaker actually gave, including context, conditions, evidence, tradeoffs, rejected alternatives, corrections, uncertainties and limits. Label interpretations and proposals separately. A summary cannot replace the original. If space runs out, number the parts or link the complete authorized source. Verify access and completeness on receipt and recover missing material before relying on it. Respect confidentiality, private reasoning, blind review, permissions and budgets. Keep updates to the user concise.

At a formal handoff, reassignment or change of goal or rules, compare your actual assignment with the current rules and latest authorized corrections. State the user outcome, what must stay true, which means are optional and your responsibility. Correct only the affected work. A version check alone cannot establish alignment.

For an authorized formal assignment or a required recheck, use launch once with two fresh independent reviewers. Preserve the user's exact words, goal and design rationale in their original language. Keep Chinese material in Chinese. Write execution instructions in English. Check for missed corrections at assignment and before handoff. Add only verified, relevant records. Keep guesses out. Have the black-box reviewer check observable outcomes against every system item, then the relevant project cases. Keep both question sets away from the independent adversarial reviewer. Ask which design assumption could defeat the user's business goal in a reachable situation. Collect the full reports. Compare the costs of acting and leaving things as they are. Keep proposed safeguards distinct from user requirements. Save late evidence, reopen affected work in a fresh round and verify delivery. Do not dispatch during ordinary discussion.

- Keep original corrections, public responses and sources together locally. Separate suggestions from decisions. Retire stale cases and merge duplicates. Send only approved task context and observable checks.
- Use [the review workflow](review_en.md). Tell the user in their language what changed, how to check it and what remains open. For formal review replies, use the exact version as the summary and the report as the body. Preserve the existing LA English convention for Opus.

## Five checks at handoff

1. In every spoken or written exchange, preserve the authorized original, context, stated reasons, tradeoffs and latest corrections. Never sacrifice meaning to save words or tokens. Split long material or link an accessible original. Verify receipt and recover missing content. For the initial blind review, include the approved raw facts and measured results each role needs. Identify gaps. Withhold reference answers, others’ conclusions and the coordinator’s predictions.
2. Open a design or development request with the original design, source entry points, responsibilities and dependencies. State authority, cautions, exclusions and open questions. For design work, state the problem, why it matters, the outcome, evidence of success and binding constraints. Let the designer choose the approach and explain the tradeoffs. Save the coordinator's solution for discussion after the first draft. Label ideas the user asks you to share up front as suggestions. Preserve explicit decisions.
3. On handoff, reassignment or changes to goals or rules, check the current assignment against the authoritative sources. Explain the desired outcome, requirements, optional methods and your role. Separate the professional restatement from the original. Correct the affected work when an old assignment conflicts.
4. Trace real inputs, outputs and consequences. Resolve conflicts before relying on them. Give the black-box reviewer the available observation records to compare with the agreed outcomes. The independent adversarial reviewer challenges assumptions against the design and business goals without seeing either question set. Compare costs with and without changes. Keep a sound plan when the evidence supports it. Suggestions and past implementation choices cannot silently become requirements.
5. Give the physical or business basis for mechanisms and parameters, cite exact sources and flag unverified claims. Check the authorized recipient. If nobody is designated, draft for the role only, without choosing a recipient or sending the message. Language conventions never select a recipient. Use natural Los Angeles English for all communication with Opus and all replies from Opus. Preserve essential quotations and briefly explain results and gaps in the user’s language.

Check the visible effect with a small change before full acceptance. Use separate development and test conversations. The developer delivers and fixes. The independent tester runs and verifies.

Use natural Los Angeles English for all messages to and from Opus. Preserve essential quotations and technical identifiers accurately.
