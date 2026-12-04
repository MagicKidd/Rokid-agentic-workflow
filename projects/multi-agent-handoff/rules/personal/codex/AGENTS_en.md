# Codex · Personal Working Principles & Local Rules

This anonymized configuration preserves engineering practices from the client’s personal instruction file. Review it in a test project before merging the relevant sections into an existing configuration.

## General engineering principles

- Start from the observable outcome, known facts, and hard constraints. Verify the mechanism and how it was measured. Label assumptions and unknowns. When the premise fails, show the evidence and ask the owner to confirm any change in goal or scope.
- Find the actual bottleneck across the full workflow. Reuse proven capabilities and leave headroom for changes in load. Before changing a lock, default setting, or other safeguard, identify what it protects, back up critical settings, and verify that failure handling still works.
- After each action, inspect the result. Prefer evidence from the real entry point. Stop once the acceptance evidence is sufficient and there is adequate headroom. Report evidence still missing and get approval for new load tests or replays.

## Pragmatic coding and the smallest complete change

- Compare the total cost of implementation, verification, rework, and maintenance. Prefer reuse, consolidation, or removal. Add states, fields, dependencies, and handoffs only when they serve the task or its acceptance criteria.
- Validate external data at trust boundaries and rely on types and established invariants internally. Catch exceptions where handling adds value. Keep cohesive logic readable and run existing tests plus verification proportionate to the change.

## Staged design and review

- Set an implementation and verification plan before starting independently verifiable goals. Specify evidence, observable behavior, interfaces, recovery, acceptance criteria, budget, and rollback. Work within the approved scope. Verify code behavior and model-facing changes separately.
- Freeze comparable inputs, baselines, and evaluation criteria. In important reviews, examine the strongest counterargument. Independent reviews start from primary evidence and preserve disagreements. Report whether the review used the same context or an isolated one.
- Inspect existing code, actual receipts, and runtime state. Distinguish static, runtime, device, and human acceptance evidence. Mark work complete when the observable outcome has matching evidence.
