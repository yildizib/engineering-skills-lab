# F-001 — tasks

[Main work](../../tasks.md#phase-2) · [Criteria](plan.md) · [Handoff](delivery-record.md)

All rows are F-001 leaf tasks. T0 approved isolated discovery. Live pilots and protection rollout require separate authorization.
The checked-in handoff is an earlier discovery snapshot; this inactive offline delivery is not full F-001 acceptance.
For this separate inactive offline delivery only, the owner marks real-client validation and the pilot **SKIPPED**, not passed. Their live observation and pilot-only rollback are not prerequisites for offline delivery or its separately authorized merge; this supersedes the live/pilot prerequisites below only for that scope. Other quality gates and all requirements for a later live rollout remain open.

| ID | Owner | Prerequisite | Criterion and completion evidence | Status |
|---|---|---|---|---|
| T0 | PO | F-002/T13 (product acceptance) | K1–K13: [verified baseline and measurement decisions](delivery-record.md#current-handoff-note) | Completed |
| T1 | Developer | T0 + authorization | K1, K9, K10, K13: [issue #13](https://github.com/yildizib/engineering-skills-lab/issues/13), separate worktree, [documented isolation limitation](t1-discovery.md); client probes NOT RUN, protection DEGRADED | Completed |
| T2 | Developer | T1 | K1, K4, K5: shared contract `6a89043`; [implementation](../../../scripts/guard_contract.py) and [offline fixtures](../../../tests/test_guard_contract.py) | Completed |
| T3 | Developer | T2 | K2–K7: v1-compatible execution, resource reservation, process tracking, reuse and cancellation evidence | In progress |
| T4 | Developer | T3 foundation | K7, K8, K12: recovery, maintenance preview/apply, reporting and retention boundaries | In progress |
| T5 | Developer | T3 foundation | K1, K9: shared decision protocol and OpenCode offline fixture results on `task/f-001-opencode`; real client verification remains gated | In progress |
| T6 | Developer | T5 offline mapping for fixtures | K1, K9: Codex adapter on `task/f-001-codex`; real client verification remains gated | In progress |
| T7 | Developer | T5 offline mapping for fixtures | K1, K9: Claude Code adapter on `task/f-001-claude`; real client verification remains gated | In progress |
| T8 | Developer | T4 ownership and T5–T7 snapshot for offline work; T4–T7 for acceptance | K9, K10, K12: inert staging, doctor, idempotent installation, migration and rollback evidence | In progress |
| T9 | Developer | T2 | K11, K13: evaluator and slot reservations `4d8842e`; trusted host verification and direct/MCP routing outstanding | In progress |
| T10 | Developer | T1–T9 | K1–K13: single candidate, adapter/gate connections, targeted checks and commit | Waiting |
| T11 | Reviewer | T10 | K1–K13: candidate review and Architect opinion PASS due to risk | Waiting |
| T12 | Developer | T11 | K9–K10: required package/build for the same candidate, verified output or justified not applicable | Waiting |
| T13 | Tester | T12 | K1–K13: independent pre-CI results and dated approval; real-client validation skipped by owner for inactive offline delivery | Waiting; real-client portion SKIPPED for offline delivery |
| T14 | Developer | T13 + authorization | K1–K13: push/PR, mandatory CI links or verified not applicable | Waiting |
| T15 | Tester | T14 | K1–K13: final report by criterion | Waiting |
| T16 | QA | T15 | K1–K13: single feature quality decision and remaining risks | Waiting |
| T17 | PO | T16 | K1–K13: product acceptance and pilot suitability based on user need, tasks and specialist evidence | Waiting |
| T18 | Developer | T17 + user permission | K9, K10, K12: OBSERVE installation in two projects and prior-state record | SKIPPED by owner for offline delivery; live rollout remains gated |
| T20 | Tester | T18 | K9, K10, K12, K13: independent pilot observations and deviation report; the PO reopens the relevant task for findings | SKIPPED by owner for offline delivery; live rollout remains gated |
| T21 | Developer | T18 + pilot completion or interruption | K10: restore user settings, including after failure or cancellation, and record rollback evidence | Pilot-only step SKIPPED by owner for offline delivery; live rollout remains gated |
| T19 | Developer | F-002/T15, T20, T21 + valid acceptance and authorization | K1–K13: authorized merge, issue, branch and worktree closure evidence | Waiting |
| T22 | PO | T19 | K1–K13: close the work record after reading specialist reports and delivery result. PROTECT requires separate permission | Waiting |

Shared files change sequentially. T6/T7 may run in parallel only if independently verifiable in separate adapters and capacity remains within the three-subagent limit; sequence them if they require the cost of a new environment. T10 may only receive integration-ready deliveries awaiting combined evidence. Except for the owner's offline-only skip above, K12 isolated experiments are mandatory for T13; T18 observes real use and is not a prerequisite for T17. T21 also applies to partial T18 failure. If T20 fails, live delivery waits; if the candidate changes, repeat the relevant gates from T11.

Local implementation and testing may begin in a separate workspace after F-002/T13. If the F-002 baseline changes, renew affected evidence. External publication and a real pilot are not conditions for local testing. T21 always runs for pilot findings. The PO reopens the relevant task; if code changes, create a new candidate at T10, reassess T11–T17 and repeat the affected pilot. If T21 rollback cannot be verified, T19 remains closed.

2026-12-12 — Execution of T14, T18 and T19 delegated to Developer. T20–T22 added for independent observation, rollback and product closure; previous IDs retained.

History: 2026-12-12 — T0 opened; product plan and logical scenarios ready, awaiting specialist opinion.
