# Project-specific model selection

Before the first specialist assignment, the PO checks the models, reasoning levels, tools and subagent support available in the client. For each role, propose the least costly sufficient model and lowest necessary reasoning level given the project's technology stack, complexity, change risk and budget. Do not infer quality or cost from a model name. Use prior successful project deliveries, current model descriptions and measured usage when available. Do not weaken acceptance or independent verification requirements to reduce token use.

| Role | Selection criteria |
|---|---|
| PO | Planning, dependencies, decisions and delivery coordination |
| Architect | Architectural boundaries and change risk |
| Developer | Technology stack, scope and complexity of code changes |
| Reviewer | Impact of changes and ability to detect defects |
| Tester | Acceptance criteria, test environment and behavioral coverage |
| QA | Independent evidence assessment and delivery risk |

On first use, populate the editable table below with options verified against the actual client catalog. The initial-planning PO and execution PO are separate rows; they may use the same model. Mark an unknown catalog or price `UNKNOWN`; do not propose fictitious models or effort levels.

| Stage / role | Proposed model / effort | Alternative model / effort | Sufficiency and transition condition | Known cost or UNKNOWN |
|---|---|---|---|---|
| Initial-planning PO | … | … | … | … |
| Execution PO | … | … | … | … |
| Architect | … | … | … | … |
| Developer | … | … | … | … |
| Reviewer | … | … | … | … |
| Tester | … | … | … | … |
| QA | … | … | … | … |

Before assigning the first specialist, ask: “Do you approve this allocation for the project, and which rows would you like to change?” The user may change individual rows or the entire table. Verify client support for changes and clarify unresolved portions. Record only an explicit final selection as approved; an unanswered draft produces neither a durable approval record nor a specialist assignment. Ask about Git permissions separately. If the main session's model has already been selected, check it and, if a change is required, request a new session using the client's supported method. For a directly invoked single role, apply the same procedure only to that role.

Compare sufficient options using the total cost of initial delivery, corrections, repeated review and testing, and coordination. Mark unmeasured prices or usage `UNKNOWN`. Use an approved alternative with a rationale when its recorded condition is met; obtain renewed explicit approval for a cost increase outside the approved profile. Do not combine independent roles for economy.

## Transition from initial-planning PO to execution PO

Once mandatory uncertainties are resolved and the final profile is approved, the initial-planning PO writes the plan, tasks, decisions, permissions including Git, approved profile, evidence and first step into the current handoff note in the existing delivery record (`delivery-record.md`, or legacy `teslim-kaydi.md`). The approved execution PO verifies the records and active model/effort, explicitly confirms taking ownership, and only then starts tasks. The initial PO is the sole owner until handoff; the execution PO is the sole owner after confirmation. There is no simultaneous shared ownership.

If the approved profiles for the two stages are identical, a new session is not required solely for handoff. If they differ and the client cannot switch the active model, use a verifiable separate session in which the approved execution PO reads the records and makes the decisions. The main client only relays those decisions as assignments; it does not make PO decisions in their place. If the separate session or active profile cannot be verified, block the handoff and tasks and report the blocker.

Store the approved table in the **Model decisions** section of `docs/quality-profile.md`, with repository identity, client name, date and user approval. Include the same scope explicitly in the memory note. Store the same decision in one Basic Memory note titled `model-secimi` under the relevant project's `Projects/<repo-id>/` folder, following the [memory scope](memory.md) rules; include the repository-relative profile path. A single-role decision does not alter the table's other rows. If Basic Memory is unavailable, the quality profile suffices as the durable record; synchronize the approved decision when memory is accessible again.

For a later task, first read the `model-secimi.md` note directly with `bm_read` from the exact project folder in the quality profile. If the note is absent, perform only one targeted project-scoped search. Verify project, client and role scope. Determine the current client from the running session or request environment; do not treat the client recorded in the profile as the identity of the current session. If the current client cannot be verified, do not use another client's approval. Reuse an approved, available and sufficient profile without requesting approval again. If the recorded conditions for an approved alternative apply, use it and state the rationale in the assignment. For a new client, unavailable model, or job requirement that approved profiles cannot satisfy, present only the changed selection to the user. Never write an unapproved selection to memory as approved. For every assignment report the actual model and effort; record when they cannot be verified.

## Worked example: selection and reuse

The following placeholder identifiers illustrate the workflow, not actual catalog offerings or approved models. In practice, fill every cell with verified client options before presenting it to the user.

| Stage / role | Proposed model / effort | Alternative model / effort | Sufficiency and transition condition | Known cost |
|---|---|---|---|---|
| Initial-planning PO | Model A / medium | Model B / medium | Planning; alternative if A unavailable | UNKNOWN |
| Execution PO | Model A / low | Model A / medium | Coordination; alternative for complex decisions | UNKNOWN |
| Architect | Model A / medium | Model B / medium | Architectural boundaries; alternative if A unavailable | UNKNOWN |
| Developer | Model A / low | Model A / medium | Implementation; alternative for complex failures | UNKNOWN |
| Reviewer | Model A / low | Model A / medium | Independent review; alternative for elevated risk | UNKNOWN |
| Tester | Model A / low | Model A / medium | Acceptance scenarios; alternative for complex failures | UNKNOWN |
| QA | Model A / low | Model A / medium | Independent evidence assessment; alternative for elevated risk | UNKNOWN |

The user changes the Developer row to a supported Model B / low and explicitly approves the final table. Save only that final table, including the changed row and approval scope, in the profile and project memory. In a later session, feature or worktree for the same verified project and client, read the scoped decision, verify availability and sufficiency, and assign Model B / low without asking again. If the user never answers the proposal, save no approved table and assign no specialist.
