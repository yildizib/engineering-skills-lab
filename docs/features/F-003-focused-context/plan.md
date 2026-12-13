# F-003 — Focused context across roles and handoffs

[Roadmap](../../plan.md#complete-tasks-with-focused-context) · [Phase 3](../../tasks.md#phase-3)

Use this practice immediately. Roll it out to installed skills as a separate change after the current F-001 offline corrections. It does not depend on a live pilot.

The goal for POs and specialists is to complete work with the smallest sufficient context without losing decisions, checks or defects. [Tasks](tasks.md) · [Evidence](delivery-record.md) · [Quality profile and mandatory checks](../../quality-profile.md).

**Architecture decision:** Adopt the Architect's recommendation to update the shared contract, templates and standalone role guides together. This keeps installed and standalone instructions consistent without a runtime change or new ADR. Preserve existing identifiers, permissions and quality gates.

**Evidence:** Developer demonstrates K1–K3 in local guides and installed copies. Reviewer checks K1–K4 on the fixed candidate. Independent Tester exercises K1–K4 in fresh offline sessions using the installed guides. Reviewer and QA compare results to the full case for K4. No criterion depends exclusively on CI. Git delivery requires separate authorization.

## Acceptance criteria

- **K1 — Assignment:** Each role starts with its goal, scope, constraints, dependencies, candidate and required checks. Link relevant sources instead of copying unrelated history or full logs.
- **K2 — Retrieval:** Read more when missing information, a changed dependency or conflicting evidence could affect the result. Never use a fixed context limit to skip work.
- **K3 — Handoff:** A fresh specialist can identify the owner, decisions, unresolved risks, evidence and next action using only the handoff and its links. Preserve authoritative records outside the summary.
- **K4 — Quality:** Compare a focused run with the full reference case. Both must identify the same mandatory checks, defects and acceptance outcome. Missing or stale evidence blocks the affected decision until resolved. Reuse valid evidence only where the existing quality rules permit it.

Record the inputs consulted, any additional retrieval and why it was needed. Report measured context usage when available; otherwise use `UNKNOWN`. A shorter prompt alone is not acceptance evidence.

## Delivery sequence

1. **Developer:** Update shared and standalone role guides and assignment and delivery templates. Preserve role authority, installation compatibility and existing gates.
2. **Reviewer:** Check the changes for lost requirements, broken references and unintended changes to role boundaries.
3. **Tester:** Use fresh sessions without a prior transcript. With a complete handoff, follow a dependency, preserve a prior decision and complete the next step. With a stale candidate or missing check, consult the source and withhold completion if unresolved.
4. **Reviewer and QA:** Independently verify the two outcomes against the reference case. The PO accepts only with evidence for K1–K4.
