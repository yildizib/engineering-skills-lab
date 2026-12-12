# Project quality profile

- Project/scope:
- Applicable sources (AGENTS.md, repo commands, CI and relevant decisions):
- Last updated and verifying Architect:

Apply existing project rules and the minimum requirements of role skills together. Record where and in which environment each command runs, the expected evidence, and whether it is mandatory. Explain undefined or inapplicable checks; missing evidence for an applicable mandatory check is a blocker.

| Check | Command or method / working directory | Environment and scope | Required / not applicable (reason) | Evidence source |
|---|---|---|---|---|
| Build (targeted / full) | | | | |
| Format, lint, unused imports, type checking | | | | |
| Unit and integration tests | | | | |
| Regression and end-to-end acceptance | | | | |
| Changed production line coverage | | | At least 80% | |
| Required CI | | | | |
| Project-defined security checks | | | | |
| Project-defined performance checks | | | | |
| Project-defined release checks | | | | |

## Tools

- Client checked and date:
- Accessible MCP tools and terminal commands; method for missing tools:
- Basic Memory project name shared by worktrees (default main) and Projects/<repo-id>/ folder allocated to this repo:
- Ignore/activation verification for the project root and each worktree, date and evidence:

## Model decisions
- Approved model/effort by role, including initial planning PO and execution PO, alternatives and switching conditions:
- Requested and actually verified profile; UNKNOWN for unverifiable values:
- Measurable token and cost scope, unknowns and client totals outside the project:

- Client, project scope, latest user approval and date:

| Role | Model | Reasoning effort | Adequacy rationale | Approved alternative and conditions of use |
|---|---|---|---|---|
| PO | | | | |
| Architect | | | | |
| Developer | | | | |
| Reviewer | | | | |
| Tester | | | | |
| QA | | | | |

- Basic Memory decision note:

## Changed line coverage

- How the diff base and the candidate's immutable commit ID are determined:
- How production files and executable added/changed lines are identified:
- Method and command for matching the coverage report to the diff:
- How changed production files missing from the coverage report are handled (do not silently exclude missing evidence from the denominator):
- Executed/total lines and percentage; at least 80% without rounding. A zero denominator is N/A with a reason; missing mandatory measurement is missing evidence.

## Test environments and evidence limits

- Logical SDK/tool versions, sharing scope, trust boundary and isolation rationale:
- Resource profile, estimated peak space, disk and concurrency limits, Guard API/access:
- Targeted build, full build after Review, platform/flavor, artifact storage and validity:
- CI triggers, pre-approval, criteria measurable only in CI and Tester final:
- Durable evidence location, local data/ignore check and closure owner (do not share private paths):

- Available independent test environment, data and rerun method:
- Boundary between simulation and real-environment evidence:
- Known environment/tool gaps, owner and pending decision:
- Release-level regression, migration, operational readiness and rollback evidence requirements, if any:
