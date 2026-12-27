# Review a handoff

The authorized coordinator runs `agent-handoff review <action>` in the project directory with one JSON object on standard input. The tool records evidence locally and prepares separate handoffs. The coordinator still opens fresh contexts, verifies their identities, sends each packet through the established channel and checks the replies. No automatic chat access or permission changes.

Every action takes string fields `task`, `stage`, and `round`. Change the round for a new version. Retries keep the request ID.

| Action | Input and effect |
|---|---|
| `start` | Supply `authorized:true`, the author's session `author`, the original request `original`, `goal`, design intent `idea` and professional restatement `instruction`. Check missing evidence before opening the two independent conversations. |
| `prepare` | Provide `version`, `candidate`, the allowed context `limits`, and two new session identifiers in `windows.reverse` and `windows.blackbox`. At both checkpoints set `checked:true` only after checking authorized sources. |
| `receive` | Send each reviewer only their own entry from `jobs`. Record `role`, `sender`, `request`, `version`, `text` from the verified reply. The independent challenger sees no test cases. |
| Project pass | After the general assessment, deliver any `next_job` to the same black-box reviewer and collect the reply with its role and request ID. Zero applicable project cases means no coverage for that pass. |
| `decide`, `finish` | Collect all required answers before deciding. Use `release_questions:true` only when cleared to check the questions. Record `decision` and `verification` separately. Recording a decision does not approve it. |

Check every system question in each new round. Report each ID and explain any missing evidence or inapplicable item. The coordinator checks for missing answers before recording the report. The legacy `topics` field no longer narrows the set. Keep examples out of the packets. Reuse approved project cases only for the matching task and stage.

Supply `rows` with start, prepare, finish or `note`. A user correction has `source`, `quote`, `response` and `response_source`. Include `later_correction` and `later_correction_source` for a subsequent change. A review finding uses `source`, `kind:"review"` and `evidence`. An approved `use` has `approved:true` and a `question` with `id`, `revision`, `input` and `criterion`. Match `use.reviewed_correction` to the latest correction source. Add `retired_reason` to retire an old record without deleting it.

Use `status` to check for missing evidence. After checking a wrong-version receipt, use `supplement` with `role` and `rejected_reply` for one linked replacement. Refer a second failure to the coordinator. Retain previous rounds. Verify authority, delivery and the final outcome independently.

Record receipts from the coordinator's foreground session after a managed turn ends. Match each response to the version and request ID. The decision packet lists roles in response order. If the approved questions or open evidence change, retain the frozen reports and start a new round for affected work only. Late evidence at close is saved before returning for review.
