# Multi-agent handoffs and independent review

[简体中文](README.md) · [Local setup](projects/multi-agent-handoff/README_en.md) · [Team rules](projects/multi-agent-handoff/rules/team_en.md) · [Review commands](projects/multi-agent-handoff/relay/skill/review_en.md)

> “Give each customer ten minutes to pick up their order after we call their number.”

Starting a ten-minute timer sounds straightforward. What happens if a customer leaves the queue and joins again? If the timer only knows the customer ID, a callback from the first visit can cancel the second one.

This framework gives teams two chances to catch mistakes before a handoff. The owner sets the goal and the scope of permission. The implementer delivers a fixed version. Two fresh sessions review it independently. The coordinator then explains **which evidence changed the decision and how the team will check the result**.

## Where the two minutes went

| Time | What the customer does | What a timer keyed by customer ID can do |
|---|---|---|
| 12:00 | Gets called, then leaves | Schedules expiry at 12:10 |
| 12:02 | Rejoins and gets called again | The new pickup window should last until 12:12 |
| 12:10 | Has had only eight minutes since the second call | The first timer can cancel the new pickup window |

A possible fix is to check the call ID before expiring a reservation. An independent tester needs to show that an old timer cannot cancel the new reservation and that a single visit still expires on time. The example illustrates the decision. The offline walkthrough below tests how the team exchanges the evidence.

## One candidate, two independent reviews

```mermaid
flowchart TD
    A["Owner supplies intent and permissions"] --> B["Coordinator checks corrections and freezes the candidate"]
    B --> C["Black-box reviewer · All shared checks"]
    B --> D["Challenger · Independent counterexample"]
    C -->|Relevant cases exist| E["Same reviewer · Project cases"]
    C -->|No relevant cases| F["Coordinator checks evidence and decides"]
    E --> F
    D --> F
    F --> G["Independent test · Failure and normal behavior"]
    G -.->|Verified findings for the next round| B
    style C fill:#dff5ed,stroke:#13795b,color:#103b30
    style D fill:#e2edff,stroke:#3564be,color:#162c55
```

**The black-box reviewer checks for regressions.** The first pass covers all 12 shared questions. Once that report arrives, the same session receives verified cases for this project, task and stage. The pickup incident becomes a regression case. Its broader lesson is to check whether a delayed operation still applies to the current object.

**The challenger looks for an overlooked assumption.** This session sees the approved request, design rationale, constraints and candidate. It receives neither question bank, the author's verdict, the coordinator's suspicions nor the other review. A useful counterexample explains how to trigger it, which safeguards apply and what the user would experience. An open question is a valid result.

**The coordinator turns findings into a decision.** If timers already check the call ID, keep the implementation and point to the evidence. If the evidence is incomplete, assign the smallest test that can settle the question. Device behavior, live services and user experience still require their own verification.

## Try the handoff in a temporary directory

From the repository root, use Python 3.11 or later. The walkthrough needs no model accounts, desktop clients or background services.

```sh
cd projects/multi-agent-handoff/relay
python3 -B -m unittest -v test_review
```

The [walkthrough](projects/multi-agent-handoff/relay/test_review.py) runs the local message queue with temporary storage and synthetic sessions. The first test dispatches both reviews, collects replies, sends the project case and records a decision. The second deliberately omits one answer. A passing mention of its ID in another answer must leave the follow-up on hold.

## Put it to work

| Goal | Start here |
|---|---|
| Adopt the review method with your own tools | [Shared rules and client guides](projects/multi-agent-handoff/rules/README_en.md) |
| Connect Codex, Claude Code, Gemini or DeepSeek Harness | [macOS setup and configuration changes](projects/multi-agent-handoff/README_en.md) |
| Dispatch reviews, collect replies and resume interrupted work | [Review workflow](projects/multi-agent-handoff/relay/skill/review_en.md) |
| Monitor project progress and outstanding work | [Optional Pulse dashboard](projects/multi-agent-handoff/pulse/README_en.md) |

### When can you step away?

The coordinator prepares two independent sessions in an authorized project. A foreground `review launch` can wait for replies for a bounded time. Once the system report arrives, the relay sends relevant project cases to the same reviewer. If the wait expires, `review collect` resumes the round with the original request IDs.

```mermaid
flowchart LR
    A["Sent"] --> B["Read by recipient"]
    B --> C["Required replies collected"]
    C --> D["Decision recorded"]
    D --> E["Outcome independently tested"]
    style E fill:#dff5ed,stroke:#13795b,color:#103b30
```

Ordinary discussion does not dispatch work. The relay does not scan chat history. The coordinator preserves the user's words and design rationale in their original language and writes execution instructions in English. Corrections and the visible responses stay local. Reviewers receive only approved material. If late evidence changes a check, preserve the original reports and reopen the affected work in a fresh round.
