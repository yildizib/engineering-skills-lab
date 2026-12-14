# FIX-001 — Report cleanup before completion

After [F-004](../../features/F-004-beads-sync/plan.md) merged, the PO announced completion without disclosing remaining local and remote branches, temporary outputs and retained worktrees. A merged PR alone cannot establish operational closure. The owner requests cleanup of unused resources and an explicit reporting rule.

| ID | Expected result | Evidence |
|---|---|---|
| K1 | Before reporting completion, the PO verifies disposition and reports removed, retained and pending resources separately from product acceptance. Unverified, pending or failed cleanup keeps operational closure open; name the owner, blocker and next action. | Reviewer and independent Tester: installed guide, clean, retained, failed and unknown cases |
| K2 | Preserve records and user data. Remove only authorized, merged, verified idle resources; no implicit deletion authority. | Developer inventory, verified backups, native rechecks and PO disposition report |

Apply the [quality profile](../../quality-profile.md) to the fixed documentation candidate. No runtime or CI-only changes. Existing merge, authorization and evidence rules apply.

Architect and PO decision: add one paragraph to Operational closure in the PO guide. Keep disposition and deletion rules in the existing resource-closure reference. Verified intentional retention is compatible with closure; unknown or unresolved cleanup is not. No ADR or new status is necessary.

2026-12-14 — Owner authorized one FIX-001 issue and PR, merge after successful verification and acceptance, issue closure and removal of unused FIX-001 branches and worktree after preserving evidence. Record post-freeze decisions on the PR and retain a verified external copy of the final task records.
