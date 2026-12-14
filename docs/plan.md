# Engineering Skills Lab — product plan

## Complete tasks with focused context

Every role should finish its assigned task with the smallest context sufficient for a correct, verifiable result. Start with the goal, acceptance criteria, constraints, relevant changes and evidence links. Retrieve more when a dependency, ambiguity, failure or risk could change the decision. Keep unrelated work out of the task.

At handoff, summarize the current state, candidate, decisions, unresolved risks and next action. Link to durable evidence instead of copying full logs or conversation history. The next owner must be able to resume and verify the result without reconstructing the conversation.

Context efficiency never overrides correctness, independent review, required tests, coverage, data preservation or acceptance criteria. If a summary is insufficient, inspect the source. Do not stop at a token limit or mark work complete with missing evidence.

**Planned adoption:** [F-003](features/F-003-focused-context/plan.md) applies this practice to shared role guides and handoff templates.

## Delivery phases

| Phase | Goal | Completion criterion |
|---|---|---|
| [1 — Role and authority contracts](tasks.md#phase-1) | [F-002](features/F-002-agent-governance/plan.md): initial project approval, model cost, PO boundary, three subagents and Git delegation | Contracts and example flows independently verified; product acceptance and authorized closure recorded |
| [2 — Resource and quality enforcement](tasks.md#phase-2) | [F-001](features/F-001-enforcement/plan.md): connect shared budget, role and quality decisions to three clients | Mandatory criteria verified on the same candidate; actual support per client, pilot, rollback and resource closure recorded |
| [3 — Focused context](tasks.md#phase-3) | [F-003](features/F-003-focused-context/plan.md): keep assignments and handoffs focused across roles | A fresh session resumes from linked evidence, detects missing or stale inputs and preserves every required check |
| [4 — Beads synchronization](tasks.md#phase-4) | [F-004](features/F-004-beads-sync/plan.md): PO keeps task records synchronized; [FIX-001](fixes/FIX-001-closure-report/plan.md): report resource disposition | The sidebar reflects authoritative assignments, dependencies and outcomes without duplicates; operational closure is verified and reported |

Identifiers reflect creation order. F-002 is implemented first; its own acceptance does not require F-001 hooks. From day one, the PO is limited to product and task management. The model profile and Git permissions are approved separately in the first project discussion. This plan does not authorize live installation or publication.
