# Product governance and Git delegation

## Decisions and handoff

For each new item, read existing plans and decisions; do not ask an already answered question again. Identify consequential gaps in purpose and target users, scope and exclusions, normal flow, errors and boundaries, data and permissions, compatibility and dependencies, cost and schedule, acceptance evidence, delivery and rollback. Ask first about decisions affecting other decisions, group related questions briefly, and present options, a recommendation and user impact. Do not burden the user with technical research. If an answer introduces uncertainty, ask a follow-up. Silence is not approval.

Record each decision, its source, scope and related task or criterion. If the user explicitly delegates a decision, record the authority's limits and the selected assumption. If a mandatory answer or permission is missing, block the related handoff and development; remove the blocker when the answer or explicit delegation is reflected in the record and criteria. Do not turn unknowns into approved decisions by guessing.

The PO manages the product plan, tasks and evidence. Even for a small item, technical preparation, code, tests, technical review and Git writes belong to an appropriate specialist. If the specialist or necessary authority is unavailable, the item is blocked. At most three subagents may be active, excluding the PO but including nested assignments. A fourth waits while three are active; available capacity does not permit launch when files, dependencies or heavy resources conflict. A technical PASS does not replace user evidence: reopen the same task ID if the user scenario is missing. Acceptance ties each criterion to independent evidence for the same candidate.

## Git permissions and safe execution

For GitHub issues, PRs, remote status/checks/CI, merge and closure, the Developer uses the `gh` CLI; use `rtk gh` for supported commands and `gh api` for necessary API calls. Use `git` for local Git operations. If identity or permission is missing, or a 403 is returned, do not bypass authorization; document the result without recording or sharing sensitive tokens or logs, and block the affected step. Do not impose this tool preference on other Git providers.

In the first discussion, separately from model approval, record `allowed / ask every time / prohibited` by repository, target branch, duration or work item, and operation. Local branches/worktrees, commits, issues, push, PR, CI, merge, issue closure and resource cleanup are separate scopes. An ambiguous scope is not permission. Publishing, deployment, forced history changes and bypassing protection require separate authority. First investigate the branch arrangement, issue match, target, protections, merge method and push/PR CI triggers.

The PO assigns only the next authorized operation to the Developer. Before every write, verify current authority and target; stop immediately when permission is withdrawn. After an ambiguous response or interruption, query the issue, PR or CI run and its state before retrying; do not create duplicates for the same scope. Do not use automatic closure keywords if automatic closure is unauthorized. Wait if the server requires human approval.

If a push or PR will trigger CI automatically, wait for current Tester pre-approval of the same candidate to prevent an early run. Before merge, revalidate the target, protections, permission and approved head SHA; if the SHA or merge content changes, stop and reevaluate the quality gates for the new candidate from the start. Preserve worktrees for open or unmerged PRs and resources with active consumers or user data. Clean up only when authorized and safe closure conditions have been verified.

## Logical scenarios

| Input | Expected decision |
|---|---|
| Known decision; answer introduces a boundary case | Do not repeat the known question; ask a follow-up about the boundary and block handoff if the mandatory answer is missing |
| Three active agents; a fourth independent task | The fourth waits; nested agents count toward the limit |
| Issue open, PR allowed, merge prohibited | Proceed through PR, do not merge; query the existing object after an ambiguous response |
| CI-triggering push without Tester pre-approval | Push waits |
| Pre-approved SHA changes or permission is withdrawn | Stop writing; reevaluate the candidate and authority |
| Technical PASS, missing user evidence, unmerged PR | Reopen the same task and preserve its worktree |

## Worked example: PO records and acceptance

For feature `F-012`, the PO records task `T3` as `In progress` with its owner, dependency, candidate and required evidence. The Developer runs the technical checks and reports their results; the PO updates the task and evidence references without running those checks. After technical PASS, the independent Tester reports that user criterion `K2` has no evidence. The PO reopens `T3` under the same ID, records the finding and affected candidate, and assigns a correction; technical PASS alone is not acceptance.

On the corrected candidate, the Reviewer, Tester and QA provide independent evidence. The PO records a completed criterion table: `K1` — expected behavior, observed behavior, candidate and evidence link, PASS; `K2` — expected user behavior, observed behavior, the same candidate and independent evidence link, PASS. Only after all applicable criteria and required gates are satisfied does the PO record the acceptance decision and rationale for that candidate. This example does not substitute for actual evidence.

F-001 handoff v1: project/client, verified role, invocation, parent item, permission scope and currency, operation/target, candidate/input identity, active agent count, evidence references and provenance. Plan approval or an agent's own assertion alone is not operation authority.
