# F-004 — PO-owned Beads synchronization

[Plan](plan.md) · [Delivery](delivery-record.md) · [Phase 4](../../tasks.md#phase-4)

Priority P1. Worktree `engineering-skills-lab-f-004`, branch `feat/f-004-beads-sync`. Use `lab:F-004/Tn` in the main project database.

| ID | Task | Owner | Criteria | Depends on | Completion evidence | Status |
|---|---|---|---|---|---|---|
| T0 | Verify worktree and database | Developer | K4 | — | Main database and ignore protection verified; CLI fallback documented | Completed |
| T1 | Define reconciliation boundaries | Architect | K1–K4 | T0 | Two-guide design approved in plan | Completed |
| T2 | Implement PO synchronization guidance | Developer | K1–K5 | T1 | `6d65385` and `c42216f`: PO-only reconciliation and agent titles; staged checks passed | Completed |
| T3 | Review role and data boundaries | Reviewer | K1–K5 | T2 | Reviewer and Architect passed `addd802`; K3/K4 finding resolved | Completed |
| T4 | Verify distribution and project checks | Developer | K1–K5 | T3 | `addd802`: 231 tests, four installation layouts, Guard and whitespace passed | Completed |
| T5 | Exercise synchronization and recovery | Tester | K1–K5 | T4 | Independent pre-CI PASS for `addd802`, 2026-12-14 09:06 UTC | Completed |
| T6 | Publish and verify CI | Developer | K4 | T5 | Issue #17, PR #18 at `addd802`; CI N/A | Completed |
| T7 | Confirm final behavior | Tester | K1–K5 | T6 | Final PASS on PR #18, 09:09 UTC | Completed |
| T8 | Assess feature quality | QA | K1–K5 | T7 | QA PASS; no applicable mandatory CI | Completed |
| T9 | Accept the delivery candidate | PO | K1–K5 | T8 | PO accepted `addd802` for K1–K5 | Completed |
| T10 | Merge and verify delivery | Developer | K1–K5 | T9 | PR #18 merged at `a240067`; accepted tree matched, #17 closed, evidence worktree retained | Completed |

Only the PO reconciles Beads after each transition, including T10 after the Developer's report. All 11 external references and 10 edges were verified. After isolated verification, the PO closed T0 and T1 with evidence notes and original assignments intact. T2 includes the owner-approved K5 naming rule.

T2/T3 — `0ad9ce5`: reopened after Reviewer identified missing cross-role closure recovery. Resolved on `addd802`.
