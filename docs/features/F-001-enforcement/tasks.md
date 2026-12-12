# F-001 — draft tasks

[Main work](../../tasks.md#phase-2) · [Criteria](plan.md) · [Handoff](delivery-record.md)

Proposed dependencies before planning; no specialists have been assigned. Scope and task separation will be finalized after T0. All rows are F-001 leaf tasks. The owner is a proposed role until assigned.

| ID | Owner | Prerequisite | Criterion and completion evidence | Status |
|---|---|---|---|---|
| T0 | PO | F-002/T13 (product acceptance) | K1–K13: base work on the accepted immutable F-002 candidate; finalize scope, pilot authorization boundary and measurement owners from the profile, Architect opinion and preparation reports | Waiting |
| T1 | Developer | T0 + authorization | K1, K9, K10, K13: map/create the single F-001 issue and prepare the workspace; authorized isolated client experiments, role identity, deny/allow and failure matrix, trusted approval channel or documented limitation | Waiting |
| T2 | Developer | T1 | K1, K4, K5: shared decision and identity contract, classification, cost/approval and retry scenarios | Waiting |
| T3 | Developer | T2 | K2–K7: v1-compatible execution, resource reservation, process tracking, reuse and cancellation evidence | Waiting |
| T4 | Developer | T3 | K7, K8, K12: recovery, maintenance preview/apply, reporting and retention boundaries | Waiting |
| T5 | Developer | T3 | K1, K9: OpenCode adapter and sample client contract results | Waiting |
| T6 | Developer | T5 | K1, K9: Codex adapter, permission and failure scenarios | Waiting |
| T7 | Developer | T5 | K1, K9: Claude adapter, version limitations and failure scenarios | Waiting |
| T8 | Developer | T4–T7 | K9, K10, K12: doctor, idempotent installation, migration and rollback evidence | Waiting |
| T9 | Developer | T2 | K11, K13: F-002 role, capacity and Git authority enforcement, candidate and evidence gates, early CI and invalidation scenarios | Waiting |
| T10 | Developer | T1–T9 | K1–K13: single candidate, adapter/gate connections, targeted checks and commit | Waiting |
| T11 | Reviewer | T10 | K1–K13: candidate review and Architect opinion PASS due to risk | Waiting |
| T12 | Developer | T11 | K9–K10: required package/build for the same candidate, verified output or justified not applicable | Waiting |
| T13 | Tester | T12 | K1–K13: independent pre-CI results and dated approval | Waiting |
| T14 | Developer | T13 + authorization | K1–K13: push/PR, mandatory CI links or verified not applicable | Waiting |
| T15 | Tester | T14 | K1–K13: final report by criterion | Waiting |
| T16 | QA | T15 | K1–K13: single feature quality decision and remaining risks | Waiting |
| T17 | PO | T16 | K1–K13: product acceptance and pilot suitability based on user need, tasks and specialist evidence | Waiting |
| T18 | Developer | T17 + user permission | K9, K10, K12: OBSERVE installation in two projects and prior-state record | Waiting |
| T20 | Tester | T18 | K9, K10, K12, K13: independent pilot observations and deviation report; the PO reopens the relevant task for findings | Waiting |
| T21 | Developer | T18 + pilot completion or interruption | K10: restore user settings, including after failure or cancellation, and record rollback evidence | Waiting |
| T19 | Developer | F-002/T15, T20, T21 + valid acceptance and authorization | K1–K13: authorized merge, issue, branch and worktree closure evidence | Waiting |
| T22 | PO | T19 | K1–K13: close the work record after reading specialist reports and delivery result. PROTECT requires separate permission | Waiting |

Shared files change sequentially. T6/T7 may run in parallel only if independently verifiable in separate adapters and capacity remains within the three-subagent limit; sequence them if they require the cost of a new environment. T10 may only receive integration-ready deliveries awaiting combined evidence. K12 isolated experiments are mandatory for T13; T18 observes real use and is not a prerequisite for T17. T21 also applies to partial T18 failure. If T20 fails, delivery waits; if the candidate changes, repeat the relevant gates from T11.

Local implementation and testing may begin in a separate workspace after F-002/T13. If the F-002 baseline changes, renew affected evidence. External publication and a real pilot are not conditions for local testing. T21 always runs for pilot findings. The PO reopens the relevant task; if code changes, create a new candidate at T10, reassess T11–T17 and repeat the affected pilot. If T21 rollback cannot be verified, T19 remains closed.

2026-12-12 — Execution of T14, T18 and T19 delegated to Developer. T20–T22 added for independent observation, rollback and product closure; previous IDs retained.

History: 2026-12-12 — T0 opened; product plan and logical scenarios ready, awaiting specialist opinion.
