# F-004 — Delivery record

[Phase 4](../../tasks.md#phase-4) · [Plan](plan.md) · [Tasks](tasks.md) · [Quality profile](../../quality-profile.md)

## Current handoff note

2026-12-14 — 2/11 completed. `6d65385` addresses PO-only reconciliation. T2 continues with owner-approved K5. Assignment example: `Developer · F-004/T2 · Standardize agent titles`. The PO verified closure of T0 and T1 with original IDs, notes, reasons and assignees after isolated verification of refusal, stale revision rejection and guarded success. T3 awaits the combined candidate.

2026-12-14 — 2/11 completed. Owner superseded the early Developer fallback: only the PO may write project tasks, including notes, assignments, status and closure. Specialist reports are inputs, not authorization to mark tasks complete. The initial 11 records predate this clarification. Reuse their IDs. T2 reopened for the PO-only workflow.

2026-12-14 — 2/11 completed. T3 Reviewer FAIL on `0ad9ce5` for K3/K4. The PO confirmed the exact T0 mapping with an explicit main-workspace MCP read; ordinary closure was rejected for the same actor mismatch as the CLI. Await architectural guidance and a verified path preserving the assignment and actual actor. No publication.

2026-12-14 — 3/11 completed. Review `0ad9ce592eb9e3b1c9e2fc5563639f6b060e44b7` against `b233ac687565753cb593346c673d154659cb27ec`. T2 Developer verified staged Guard `[]`, whitespace and scoped links. The 11 main database IDs in T0–T10 order have prefix `engineering-skills-lab-` and suffixes `qad`, `oig`, `4oh`, `kob`, `6js`, `c9c`, `65h`, `vlk`, `phf`, `a4r`, `tu0`. The first attempted closure was rejected due to actor mismatch. Reconcile in dependency order.

2026-12-14 — 2/11 completed. T1 Architect approved the two-guide design. T2 Developer to synchronize the table via verified CLI and freeze the local candidate. `feat/f-004-beads-sync` in `engineering-skills-lab-f-004` starts from `b233ac687565753cb593346c673d154659cb27ec`. The owner authorized the normal GitHub flow after tests. No PR yet.

## Evidence

T0 Developer confirmed the main database location and local-data protection. An exact CLI query for `lab:F-004/T0` returned no existing issue. MCP context showed the main workspace but did not consistently report a database. The PO uses the direct task-scoped CLI fallback and checks the returned IDs.

| Criterion | Required evidence | Result |
|---|---|---|
| K1 | Table-first updates and reconciliation | UNKNOWN |
| K2 | Stable identity and sidebar details | UNKNOWN |
| K3 | Transitions and terminal outcomes | UNKNOWN |
| K4 | Database binding, failure handling and recovery | UNKNOWN |
| K5 | Role, task ID and meaningful purpose in subagent descriptions | UNKNOWN |

## Final acceptance

Pending independent verification, QA and PO decision.
