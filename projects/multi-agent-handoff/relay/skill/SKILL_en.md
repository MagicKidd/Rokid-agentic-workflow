---
name: four-agent-handoff
description: Deliver authorized requests and receipts between native project sessions on a local collaboration bus.
---

# Project collaboration

Use the project board at `~/Documents/AgentCollab/<project>/BOARD.md`. Read the topic in `topics/<topic>/THREAD.md`. The project registry stores each native session, title, directory and default route.

Send a request from the actual project session with `agent-handoff send --from <role> --to <role> --topic <topic> --body 'authorized summary'`. Use `--file` for an approved Markdown body and `--to-session` for an exact recipient. A one-time handoff authorizes one delivery. Ongoing coordination requires the corresponding authority. Only assign DeepSeek on explicit request and obtain independent review.

Use `bind --title 'title'` from the relevant session to set its default. Create a native session with `new-window --project <project> --role <role> --client-cwd <dir> --title 'title'`. Pass a compatible `--model` and `--effort` for Codex or Claude when needed. The project registry retains the selection. Creating a window changes that role's default route. Check other active work before using the new default.

Prefer desktop-visible Codex sessions. The creation entry point uses the official app server. Use a CLI Codex session only when explicitly authorized. Use Claude Code CLI for the Claude role. For CLI sessions, send the initial task first, then open `agent-handoff-terminal --project <project> --session <id> --mode watch`. The launcher verifies the canonical registry and project roots. Watch mode is read-only. Interactive takeover or explicit resume requires an idle target and the dispatch and turn locks. Preserve the launcher's `--no-daemon` handling. If desktop launch fails, report the error and use the same supervised terminal entry point.

Recipients read the original with `read <message-id>` and reply with `reply <message-id> --from <role> --summary 'conclusion'`. Use `--body`, `--file` or an approved Markdown artifact for details. Read-only notifications need only a read. Receiving a reply grants no authority to forward it. For an offline session inspect its inbox. Retry a request with the original stable ID.

Discuss mode supports isolated read-only review through source/list/glob/grep and hides other first-round reviews. Work mode permits authorized project actions. Only work turns can enter a busy desktop Codex queue; keep isolated discuss reviews in a suitable independent session. Specify subsequent rounds explicitly. Additional rounds above three or more than 24 requests on a topic need an extension reason.

DeepSeek uses the native project, bind, send, inbox, read, reply and status tools. Claude's foreground hook reports replies. For uncertain delivery query status by the original ID. Isolate an interrupted turn only after verifying its original process has exited.

## Review at formal handoff

For an authorized formal assignment or a required recheck, use launch once with two fresh independent reviewers. Preserve the user's exact words, goal and design rationale in their original language. Keep Chinese material in Chinese. Write execution instructions in English. Check for missed corrections at assignment and before handoff. Add only verified, relevant records. Keep guesses out. Collect replies until the system checklist and relevant project cases are covered. Keep both question sets away from the independent challenger. Save late evidence, reopen affected work in a fresh round and verify delivery. Do not dispatch during ordinary discussion.

- Keep original corrections, public responses and sources together locally. Separate suggestions from decisions. Retire stale cases and merge duplicates. Send only approved task context and observable checks.
- Use [the review workflow](review_en.md). Tell the user in their language what changed, how to check it and what remains open. For formal review replies, use the exact version as the summary and the report as the body. Preserve the existing LA English convention for Opus.

Keep the original request, context, architecture and entry points distinct from the design goal, professional restatement and authorization. Check the visible effect with a small change before full acceptance. Use separate development and test conversations. The developer delivers and fixes. The independent tester runs and verifies.

Use natural Los Angeles English for all messages to and from Opus. Preserve essential quotations and technical identifiers accurately.
