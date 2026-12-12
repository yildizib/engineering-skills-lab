# F-002 — Agent governance and Git delegation

## K10 — English project content

All agents may converse with the user in the user's language. All authored project content must be in English, regardless of the conversation language. This applies to plans, task and handoff records, memory notes, skills, templates, documentation, code and identifiers, comments, test descriptions, diagnostics, reports, branch names, commit messages, issue and PR titles, bodies and comments, CI summaries, and release notes. Summarize user requests in English rather than copying non-English chat into project artifacts.

Apply this rule to every role and installed copy. For F-002, migrate the Lab's current first-party content and update issue #11 in place using `gh`. Do not rewrite published history or user-authored records. Preserve external contracts, literal input data, proper names and required localization fixtures. Migrate internal paths and references together; preserve compatibility for installed consumers and previously stored project records.

Developer inventories the content, verifies cross-references, packaging and compatibility, and supplies an English delivery report. Reviewer checks the actual diff. Tester independently exercises a non-English user request, English artifacts, existing issue update, fresh installation and upgrade. QA requires evidence for K10 alongside K1–K9. The earlier candidate's results do not authorize publication of the new candidate.

[Phase 1](../../plan.md) · [Tasks](tasks.md) · [Quality profile v2](../../quality-profile.md) · [Model guide](../../../agents/skills/agent-sdlc/references/model-selection.md) · [Git hygiene](../../../agents/skills/agent-sdlc/references/git-hygiene.md)

**Goal:** Let the user select the project scope once. The PO translates product needs into verifiable tasks and delegates technical implementation and delivery operations to specialists. Success is measured by the total cost of accepted work and demonstrated user behavior.

## Initial planning with the user: mandatory clarification

For every new work item, before finalizing the plan and tasks, the initial planning model **clarifies all open questions that could change the outcome with the user**. Product decisions for the new work are assessed separately even when the project profile is approved.

1. Compare the user request, valid project decisions and existing documents. Do not repeat questions with known answers. Identify conflicting decisions.
2. According to the work, identify gaps in goal and target user, scope and out-of-scope behavior, normal flow, error and boundary cases, data and permissions, compatibility, dependencies, cost and time, acceptance evidence, delivery and rollback conditions. Do not burden the user with details that can be researched technically.
3. Ask questions affecting other decisions first. Present related questions in short groups; explain options, recommendation and user impact. Follow up if an answer creates new uncertainty. Do not treat silence as approval. If the user delegates a decision, record its scope and the chosen assumption.
4. Link every open issue to the relevant acceptance criterion and task in the plan: question → answer or explicit delegation → decision → impact. Without a required answer, the affected task remains **Blocked**. Independent analysis may continue. Return to clarification if the Architect's opinion raises a new product decision.
5. The initial planning model summarizes scope, tasks, acceptance criteria and authority boundaries to the user. It does not request renewed approval for matters resolved by existing user instructions. While a required question or conflict remains open, it does not consider the plan complete, hand off to the execution PO or start affected development.

## Initial setup and continuation

**Clarification record for these two items (2026-12-12):** The user selected merge and closure as the delivery goal for F-002 and F-001 (K5–K6, T14–T15); each feature will be tracked by one GitHub issue in its own phase (K5, T2). Reuse a matching issue if one exists. Delivery is not complete until merge and closure of the relevant issue are verified. Remove only merged, unused task branches/worktrees without user data. Record the reason and owner for resources that must be retained. Do not automatically authorize other work.

**Decision after Architect review:** Initial preparation belongs only to the authorized Developer; Architect input is not an execution handoff. The model table separates the PO's initial planning and execution stages; requested and observed model/effort and usage are recorded separately. Client totals are not project cost. No additional technical service is required. Candidate commit, evidence-record revision and merge SHA are kept distinct. Plan input versions are fixed at T2.

1. The PO reads the stable repo identity, client, current project rules and `docs/quality-profile.md` record. Worktrees of the same clone use the same profile. A project name alone or pilot approval in another project is insufficient.
2. Load the project's `Projects/<repo-id>/model-secimi.md` record. Use an approved, valid profile without asking again. If records conflict, do not assume broader authority. If memory is unavailable, use the verified repo record and record synchronization as pending work.
3. If no valid approval exists at initial project planning, the planning model fills in a model/effort and alternatives table for the six roles using the actual client catalog, showing initial planning and execution PO separately. **Before the first specialist assignment**, ask: “Do you approve this distribution for the project, and which rows would you like to change?” The user may change individual rows or the whole table. Verify changes are supported; treat only an explicit final selection as approval and clarify only uncertain parts. Do not record a draft or silence as approval. Ask about Git permissions separately.
4. After approval, record repo, client, date, role, model identity, supported reasoning level, alternative, transition condition, user decision and version in the profile and project memory. Git permissions are kept in a separate `git-yetkileri.md` memory record and profile section; do not store access keys. Revocation and narrowing also apply to pending tasks.
5. **Do not resubmit a valid decision for approval in the same project.** A new session, feature, task, branch, worktree, agent or planning round does not reset approval. If the user requests changes, update only changed rows and preserve the rest. For a new client or inaccessible model, use approved options first. If a mandatory change falls outside approval, ask only about that new decision. If the PO session does not support the selected profile, report the need for a new session. Do not present an unknown reasoning level as verified.

### How to prepare a model proposal

| Role | Quality-determining work | Example that may require a stronger profile |
|---|---|---|
| PO | Requirements, acceptance and dependency management | Conflicting product goals, multiple deliveries |
| Architect | Technical boundaries and rollback | Concurrency, migration, data loss |
| Developer | Bounded and verifiable changes | Shared contract or multiple systems |
| Reviewer | Regression and defect detection | Authority, data integrity or process races |
| Tester | Independent behavior and failure scenarios | Multi-client cancellation and recovery |
| QA | Adequacy of candidate-bound evidence | Conflicting results and delivery risk |

Each row shows actual default and alternative model/effort, adequacy rationale, known cost or `UNKNOWN`, and transition condition. First eliminate candidates that do not meet required tool, context and correctness conditions. Compare the rest by total initial delivery, correction, re-review/testing and coordination cost. Without measurement, do not infer price or quality from model names; propose the lowest adequate profile and show uncertainty. Update the proposal if rework increases; do not switch to an unapproved provider. Do not combine mandatory independent roles to save money.

## PO task and product control

- Assignment: user need → K number → observable result and counterexample → single owner → dependency → required evidence. Provide task scope, target files/areas, candidate identity, budget and required references. Do not forward the entire chat or large logs.
- The PO manages the product plan, tasks, Beads, profile, memory, handoff and acceptance areas. The PO does not alter specialist reports. Delegate technical or architectural document changes to their owner. Read status and reports only. Do not perform code, test, lint, build, installation, technical review, QA, CI or Git write operations. A one-line change or missing specialist is not an exception.
- At each delivery the PO assesses whether the right need is met, evidence covers the relevant behavior and changes are in scope. For example, a report showing a cache was written for offline invoices is insufficient; Tester evidence is needed that the application opens without a network and displays a previously retrieved invoice. If missing, reopen the same task with a reason. Technical PASS does not mandate product acceptance; the PO cannot override a missing technical PASS either.
- The PO starts subagents only for ready, mutually independent work. At most **three active subagents** at once besides the PO; subagents spawning agents is disabled by default. Permitted nested agents share the same pool. A suspended agent that can continue working holds capacity. Start a new task after completion or verified stoppage. Sequence conflicting writes. The Developer prepares separate worktrees for separate authors. Three agents do not change the one-heavy-operation limit.

## Git Flow: decision and execution

**For GitHub, the Developer uses the `gh` CLI directly.** For issues, PRs, remote status, checks, CI, merge and closure, use `rtk gh` where supported and `gh api` when necessary. Use Git for local branches, worktrees, commits and push. If the CLI or authorization is missing, block the affected step and report missing authority and unverifiable information without sharing secrets. For example, a 403 querying protection does not mean protection is absent. This tool preference does not expand operational authority or apply to other Git providers.

First determine the project's branch arrangement, issue requirement, target branch, protections, merge method and CI triggers. For each scope record `allowed / ask every time / prohibited` and repo, target branch, duration or work boundary. Do not assume permission for an undefined operation. Publication/deployment, forced history changes and bypassing protections are not authorized by this profile.

| PO decision and condition | Developer operation | Result for PO to read |
|---|---|---|
| Work scope final, issue required and authorized | Search for the same work identity; link an existing issue or create/update one | Issue ID and acceptance criteria |
| Task ready, write area allocated | Create branch/worktree or use safe area; targeted checks and commit | Area, branch, commit and results |
| Push/PR authorized, no early CI risk | Push and draft PR if needed; if CI would be triggered, wait for Tester preliminary approval | Source and target branch, PR, head SHA |
| Current Tester preliminary approval exists | Trigger required push/PR and CI or link automatic run | Run ID, time and same candidate |
| Reviewer, Tester final, QA and PO acceptance complete; merge authorized | Reverify target, protections and expected head SHA; stop on mismatch, otherwise merge | PR status and merge identity |
| Merge and retention conditions verified | Check automatic closure; close issue if needed. Perform authorized branch and worktree cleanup | Issue status, removed/retained resources and rationale |

The PO assigns only the next step within authorization. Recheck current authorization and target before every write. On an ambiguous API response, query actual status before creating a second issue, PR or CI run. Wait if the Git server requires human approval. Do not use closing keywords if automatic closure is unauthorized. If merge content changes, return to the new-candidate flow.

## Acceptance scenarios

The Developer will prepare contract examples; the independent Tester will exercise the following behaviors on a fixed candidate before CI using isolated task and Git records. The Reviewer will assess role boundaries and QA the evidence for the same candidate. F-001 separately performs real hook experiments.

| K | Valid path and counterexample |
|---|---|
| K1 | A table is presented during initial planning; the user changes one row. Only the final table is written to both records. A different feature and worktree in a new session use the same selection with **zero repeated approvals**. No record or specialist assignment for an unanswered proposal. Approval does not transfer to another project |
| K2 | Select an adequate economical profile and approved alternative; do not invent unknown pricing. Ask again for cost increases outside the profile |
| K3 | The PO updates the task and evidence link; delegates code, tests, technical checks and Git writes to a specialist even for small scope. Without a specialist, the task is blocked |
| K4 | While three independent tasks run, a fourth waits. Nested agents cannot exceed the limit. Conflicts over the same file, dependency or heavy operation wait even when capacity is available |
| K5 | The Developer finds the `gh` CLI rule for GitHub operations in the installed role guide. With an open issue, permitted PR and prohibited merge, proceed as far as PR. Do not create duplicates on retry; stop writes when permission is revoked. Do not interpret 403 as absence of checks |
| K6 | A push triggering early CI waits; merge stops if the approved SHA changes. Retain the worktree of an unmerged PR |
| K7 | If technical PASS exists but the user scenario is missing, the PO reopens the work with the same ID. At acceptance every K is linked to the candidate and independent evidence |
| K8 | The orchestration report shows tasks, reopenings, peak agent count, actual profile, model transitions, measurable token/cost and role violations. An unmeasurable value is not zero |
| K9 | Known decisions are not asked again during initial planning; missing or conflicting requirements are queried. A new boundary case in an answer prompts follow-up. An unanswered mandatory decision blocks handoff and related development. The blocker clears when the answer or explicit delegation is reflected in the record and task criteria. Tester exercises the same scenario with incomplete and complete answers |
| K10 | A request in the user's language produces English project artifacts; verify issue #11, a fresh installation and an upgrade while preserving existing user files and identifiers. Negative case: a non-English authored artifact or an upgrade that overwrites a user modification fails acceptance; user-language conversation and preserved legacy identifiers are not failures |

F-002 covers contract and assignment behavior. Handoff to F-001 v1: project/client, verified role, invocation, parent work, scope and currency of authority, operation/target, candidate/input identity, active agent count, evidence references and provenance. Plan approval or an agent's own assertion alone does not authorize an operation.
