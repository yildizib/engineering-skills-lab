# F-004 — PO-owned Beads synchronization

[Roadmap](../../plan.md) · [Phase 4](../../tasks.md#phase-4) · [Quality profile](../../quality-profile.md)

Keep the existing task table authoritative and make the same work visible to users of the Beads sidebar. The PO owns synchronization. No plugin, runtime, agent limits, Git authority or acceptance gates change.

| ID | Required outcome | Evidence |
|---|---|---|
| K1 | After planning, assignment, handoff, state or dependency changes and closure, update the table first and reconcile the corresponding task. Check drift at startup and before closure. | Developer and Reviewer: installed guidance; Tester: isolated lifecycle |
| K2 | Use stable work/task identity including closed items. Populate the sidebar's title, description, criteria, priority, owner, prerequisites, notes and closure reason. Preserve unrelated content and avoid duplicate records or notes. | Tester: fresh and repeated sync against disposable Beads data |
| K3 | Map existing statuses, retain integration readiness, distinguish blocked, successful, failed and cancelled outcomes, and reopen the original ID. | Tester: check sidebar-visible fields and classifications offline |
| K4 | Verify main database identity, use supported MCP operations directly and delegate missing CLI capabilities. On ambiguity or outage preserve the table, record pending sync and reconcile safely. | Reviewer and Tester: duplicate, mismatch, interruption and recovery cases |

QA assesses all four criteria on the reviewed SHA. No CI-only behavior. Publish one issue and PR only after passing tests and independent pre-approval.

**Architecture decision:** Accept the Architect's two-guide design. Keep synchronization triggers in the PO skill and reconciliation details in the shared tools guide. The existing sidebar reads criteria from the description and derives readiness from dependencies. No plugin change, new ADR or runtime is needed.
