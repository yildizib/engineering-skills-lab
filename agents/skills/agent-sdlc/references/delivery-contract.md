# Shared agent delivery contract

Each specialist sends the task handoff, blocker and re-verification result to the assigned recipient as a single valid YAML code block (the Architect's candidate opinion goes to Reviewer, via the main agent if necessary). Do not omit the fields below; keep additional explanation in summary or a linked report. The main agent must be able to access the report. Link durable evidence instead of rewriting detailed reports and logs. Fields must be transferable to the work record; role-specific reporting obligations still apply.

Apply the [focused context guide](focused-context.md). Include the owner, decisions, unresolved risks, evidence and next action in the existing fields or an accessible linked report. Record sources consulted, additional retrieval and why, and measured context usage and scope or `UNKNOWN` in the summary or linked report. Preserve the YAML fields and existing role-specific evidence requirements below.

```yaml
task: F-012/T3
role: developer
status: Ready for integration
commit: "139f5a6f97f956f533b28ef4b31042bfb629c606"  # example full Git ID
branch: feature/F-012-T3
worktree: worktrees/clone-id/task-id
criteria: [K1, K2]
checks:
  - name: unit
    result: PASS
    evidence: "test command and report path"
  - name: integration
    result: PENDING
    reason: "Run after the T2 storage module is integrated"
blockers: []
pending: ["integration test after T2"]
findings: []
summary: "Source delivery can be integrated; integration verification is pending."
```

- `role`: architect, developer, reviewer, tester or qa. Recognize legacy `mimar` as architect when reading existing reports.
- `status`: Waiting, In progress, Ready for integration, Blocked or Completed for new reports. On read recognize Pending and legacy Bekliyor as Waiting, and recognize legacy Sürüyor, Entegrasyona hazır, Engelli and Tamamlandı respectively. The specialist proposes; PO records the actual task status. Only Developer uses Ready for integration for source delivery to be verified in the combined candidate; it does not mean Completed.
- `commit`: full Git ID of the verified immutable candidate or source delivery. When recording the report PO compares this value with the assigned candidate's `git rev-parse --verify '<candidate>^{commit}'` output. On mismatch request a corrected report. For tasks with no candidate yet, such as planning, use `null` and a plan/ADR reference; if no branch or worktree exists, use `null` and a reason. Explain which revision each piece of evidence belongs to; evidence for a previous revision is not evidence for the current candidate.
- `checks`: relevant check/criterion, result (PASS, FAIL, UNKNOWN, PENDING or N/A), command/report/environment used and evidence. PENDING is only work not yet done; UNKNOWN means insufficient evidence; N/A means a genuinely inapplicable check and requires a reason. Do not mark a failed or missing mandatory check PASS/N/A.
- `blockers`, `pending`, `findings`: separate open blockers, remaining dependencies and findings. For a finding include criterion/check, impact, evidence and required owner; distinguish suggestions from blockers. Use an empty list if none. State report scope in `summary`.
- Record the durable `worktree` path relative to the Lab root (relative to the project root for the main copy); resolve the absolute path only in the local assignment. Report resource handoffs and open cleanup in the summary. Candidate SHA, evidence record revision and merge SHA are separate.

## Role-specific evidence

| Role | Required additional information |
|---|---|
| Architect | Plan/ADR link, dependencies, decision rationale; for candidate review, commit and alignment opinion (aligned/deviation/insufficient evidence). |
| Developer | Change reference, local test/build results and selection rationale; coverage numerator/denominator and percentage, pending integration checks. |
| Reviewer | Blockers/suggestions, file location and impact, check evidence, architectural assessment for the same commit and [Architect opinion if risk warrants it](quality-gates.md), regression test name and result if applicable. |
| Tester | Expected/observed result for each criterion, environment/version, candidate input verification and scenario evidence. Temporary PENDING and outstanding work only for criteria measurable in CI; at closure PASS/FAIL/UNKNOWN for each criterion. State pre-CI approval time and the relevant job's run link for evidence from CI. If using previous evidence, explain its validity. |
| QA | Feature/fix or release scope, candidate ID, relevant report/CI links, evidence gaps and remaining risks; in checks a `name: qa-quality` row with result PASS/FAIL/UNKNOWN. |

PO keeps reports with traceable links in task and delivery records; PO does not perform specialists' work.

The orchestration report shows task and reopening counts, peak active subagent count, requested and actually verified model/effort, model switch and rationale, scope of measurable tokens and cost, and role violations. Unmeasurable usage, cost or profile is `UNKNOWN`; do not assume zero or treat client totals as project cost.
