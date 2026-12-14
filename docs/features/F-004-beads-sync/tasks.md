# F-004 — PO-owned Beads synchronization

[Plan](plan.md) · [Delivery](delivery-record.md) · [Phase 4](../../tasks.md#phase-4)

Priority P1. Worktree `engineering-skills-lab-f-004`, branch `feat/f-004-beads-sync`. Use `lab:F-004/Tn` in the main project database.

| ID | Task | Owner | Criteria | Depends on | Completion evidence | Status |
|---|---|---|---|---|---|---|
| T0 | Verify worktree and database | Developer | K4 | — | Main database and ignore protection verified; CLI fallback documented | Completed |
| T1 | Define reconciliation boundaries | Architect | K1–K4 | T0 | Two-guide design approved in plan | Completed |
| T2 | Implement PO synchronization guidance | Developer | K1–K4 | T1 | Verify and document the owner-authorized cross-assignee close | In progress |
| T3 | Review role and data boundaries | Reviewer | K1–K4 | T2 | K3/K4 closure path missing on `0ad9ce5` | Blocked |
| T4 | Verify distribution and project checks | Developer | K1–K4 | T3 | Package, installed guides, full suite, Guard and whitespace | Waiting |
| T5 | Exercise synchronization and recovery | Tester | K1–K4 | T4 | Disposable lifecycle and negative cases; dated pre-approval | Waiting |
| T6 | Publish and verify CI | Developer | K4 | T5 | One issue and PR, applicable checks or documented N/A | Waiting |
| T7 | Confirm final behavior | Tester | K1–K4 | T6 | Final same-candidate verdict | Waiting |
| T8 | Assess feature quality | QA | K1–K4 | T7 | Independent QA verdict | Waiting |
| T9 | Accept the delivery candidate | PO | K1–K4 | T8 | Record criterion decisions and accepted SHA | Waiting |
| T10 | Merge and verify delivery | Developer | K1–K4 | T9 | Confirm remote tree, issue closure and resource disposition; report to PO | Waiting |

Only the PO reconciles Beads after each transition, including T10 after the Developer's report. All 11 external references and 10 edges were verified. PO owns pending synchronization. CLI and MCP rejected T0 closure because the actor differed from the role assignee. Preserve the existing IDs.

T2/T3 — `0ad9ce5`: reopened after Reviewer identified missing cross-role closure recovery. Await verified resolution.
