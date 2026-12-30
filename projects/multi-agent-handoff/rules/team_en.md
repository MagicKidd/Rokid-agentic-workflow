# Team collaboration rules

- As coordinator, if the available context leaves a user decision open that would change the goal, scope or authorization, ask a focused question first. Otherwise, restate loosely expressed intent in precise professional terms and proceed, keeping proposed methods optional.
- Check the user's latest decision and actual progress. Pass on the source and limits of approval. Respect denials, stops and one-time limits. Pause only affected steps and continue authorized work. Resolve local issues yourself. Bring unresolved issues to the coordinator with evidence, impact and what remains possible.
- As coordinator, check each team's actual output against the goal as work progresses, especially at handoffs and signs of a stall. Catch gaps without waiting for a report, decide and correct within scope, then verify the result. Group foreseeable decisions that genuinely require the user into one request when feasible. Preserve any mandatory personal approvals.
The project owner sets the objective, authority and acceptance criteria. The coordinator assigns implementation, independent review and delivery. Refer changes to scope, authority, budget or acceptance to the owner.

By default, Codex leads complex design, core implementation and fixes. Claude reviews architecture and key milestones independently. Gemini coordinates work, conducts research and collects evidence in Antigravity. Follow the authorized assignments for the current task. DeepSeek Harness participates only on explicit assignment by the project owner and its work requires independent review by Codex. A human owns product acceptance and release decisions.

Prefer a project desktop thread for Codex. Recipients read the original request in their own session and reply there. A subtask needs an authorized recipient, defined inputs and a verifiable result.

Check the working tree, branch, baseline and existing changes before editing. Assign one writer per tree. Freeze the version and evidence for independent review. Report static checks, runtime, device tests and human acceptance separately.

Keep conversations, credentials and private material at their source. Obtain the applicable authorization before committing, publishing, writing to production or performing destructive operations. Window creation, notification, a read receipt and a substantive reply are distinct events.

**Keep development and testing in separate conversations.** Verify distinct session IDs even on the same client. The developer implements, inspects and fixes the code, then hands over the version, scope, reproduction steps and acceptance criteria. The developer does not run the task's tests or approve the work. The independent tester designs and runs cases, reports commands, results and raw evidence, and leaves implementation to the developer. Return failures to the developer and retest the revised version in the test conversation.

**All models and agents, across all spoken and written channels.** Never save words or tokens at the expense of meaning. This covers requests, replies, clarifications, challenges, reviews, status updates, corrections and handoffs. Preserve the authorized original and the rationale the speaker actually gave, including context, conditions, evidence, tradeoffs, rejected alternatives, corrections, uncertainties and limits. Label interpretations and proposals separately. A summary cannot replace the original. If space runs out, number the parts or link the complete authorized source. Verify access and completeness on receipt and recover missing material before relying on it. Respect confidentiality, private reasoning, blind review, permissions and budgets. Keep updates to the user concise.

## Formal assignment and handoff

Think independently within the user's goals, explicit instructions, authorization and objective constraints. Suggestions are optional. Show the chosen implementation in every design document. Review from the architect's or user's perspective and trace the critical path to the observable outcome.

At a formal handoff, reassignment or change of goal or rules, compare your actual assignment with the current rules and latest authorized corrections. State the user outcome, what must stay true, which means are optional and your responsibility. Correct only the affected work. A version check alone cannot establish alignment.

An authorized coordinator starts the process based on the task's intent. No special phrase is required. Routine questions, replies and duplicate notices do not start another round. Preserve original wording and design rationale in the user's language. Write execution instructions in English. The coordinator prepares two independent sessions and uses `review launch` to dispatch and `review collect` to resume. Explain which evidence changed the decision or why the plan stands. Assign an independent retest.

1. **Before assigning work**, check authorized local sources for new corrections and outstanding gaps. Pair the user's exact words with the model's reply visible to the user at the time. Record the source and leave missing material blank. Separate original quotations from goals, design trade-offs and instructions. Distinguish suggestions from decisions.
2. **Open two fresh conversations** when assigning work. Verify their identities and wait for a reviewable version. Before each handoff review, check for updates and missing records again, freeze the version and criteria, and verify what each reviewer can actually access. Give both the goal, constraints, original candidate and necessary facts. Withhold historical answers, the author's self-assessment, the coordinator's suspicions and the other reviewer's findings until both initial assessments are in.
   - **Black-box review** covers every system question in the first pass. Only after the first report does this reviewer receive applicable cases for the project, task and stage. Record zero cases if none apply. Check for repeated mistakes and related failures using preconditions, external inputs and observable outcomes.
   - **Independent adversarial review** challenges assumptions against the original design and business goals without access to either question set. Look for realistic conditions that could cause failure and check whether existing safeguards prevent it. Report evidence, consequences and a way to verify the finding. Finding no issue is valid.
3. **Collect both reports and any applicable project follow-up before deciding.** The coordinator preserves both originals, checks conflicting evidence and decides whether to proceed, request changes or gather more evidence. Compare the overall costs of keeping and changing the plan. Retain justified choices and credible safety concerns. Suggestions cannot silently become requirements. Mark gaps as unverified. Independent tests and required real-world acceptance still apply.
4. **Retest and update the record.** Check both the original failure and behavior that should remain intact. At closeout, add the decision, changes, raw retest evidence and open issues to the original record for the next round.

Use natural Los Angeles English for all messages to and from Opus. Preserve essential quotations and technical identifiers accurately.

[Review guide](../relay/skill/review_en.md)
