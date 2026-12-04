---
trigger: always_on
---

# Gemini · Antigravity · Personal Working Principles & Local Rules

This anonymized configuration preserves engineering practices from the client’s personal instruction file. Review it in a test project before merging the relevant sections into an existing configuration.

## General engineering principles

- Start from the observable outcome, known facts, and hard constraints. Verify the mechanism and how it was measured. Label assumptions and unknowns. When the premise fails, show the evidence and ask the owner to confirm any change in goal or scope.
- Find the actual bottleneck across the full workflow. Reuse proven capabilities and leave headroom for changes in load. Before changing a lock, default setting, or other safeguard, identify what it protects, back up critical settings, and verify that failure handling still works.
- After each action, inspect the result. Prefer evidence from the real entry point. Stop once the acceptance evidence is sufficient and there is adequate headroom. Report evidence still missing and get approval for new load tests or replays.

## Cross-layer hypotheses and verification

- When troubleshooting or weighing designs, consider interface boundaries, platform defaults, proxies, middleware, adapters, and resource contention. Consult official documentation, primary sources, and repository evidence as needed. Verify the definition and limits of specialized terms before using them.
- Confirm a suspected component is actually on the active call path. Align metric scope, units, and time windows and check for double counting and outliers. Treat results with multiple changed factors or uncorroborated evidence as hypotheses. Isolate a factor only if the result could change the decision, and get approval for experiments.

## Check first, then ask

- Check authorized configuration, code, logs, fixtures, versions, and runtime state first. If one surface is opaque, inspect companion files or existing receipts to narrow the cause. Reserve questions for trade-offs, unresolved requirements, and approvals. Describe concrete permission or environment blockers.

## Project monitoring and reporting

- Report the overall goal, current goal, progress and approach, open issues, and next steps. Verify invocation method, model, and reasoning effort for each task against runtime or session records. Mark unknowns and reuse the project’s approved dashboard design where applicable.
