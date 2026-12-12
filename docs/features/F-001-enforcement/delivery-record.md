# F-001 — delivery record

[Main work / Phase 2](../../tasks.md#phase-2) · [Profile](../../quality-profile.md) · [Plan](plan.md) · [Tasks](tasks.md)

Owner: execution PO. Status: shared contract development. No delivery candidate or PR yet.

| Criterion | Expectation, owner, environment and stage | Candidate and evidence | Result |
|---|---|---|---|
| K1–K13 | [Criteria matrix](plan.md#logical-review-and-acceptance-scenarios) | Separate by criterion at first delivery; retain evidence from previous candidates | Pending |

## Current handoff note

2026-12-13 — 2/23 tasks complete. The Architect confirmed that unknown client signals can be represented without granting authority. The PO accepted T1 as discovery with documented limitations and opened T2 for the shared contract only. Capability evidence, policy decisions and observed effects must remain distinct. Real-client enforcement remains blocked until combined isolation works, including private binding where applicable, and the affected tool paths are independently verified.

2026-12-13 — T1 isolation controls: network restrictions worked on the tested local endpoints, but the combined filesystem and network boundary prevented the Python and Node controls from starting. Client permission probes for OpenCode 2.5.1, Codex 0.175.0 and Claude Code 2.1.236: **NOT RUN**. Behavior: **UNKNOWN**. Effective protection: **DEGRADED**. No weaker isolation was used. Synthetic TypeScript, V8, package and Python fixtures demonstrate feasibility only. Empty coverage reports cannot support a passing result.

2026-12-13 — 1/23 leaf tasks complete. F-002/T15 closed. The verified merge `55657bd66e81181735733943fc7e7e8a4a774d7d` matches the [accepted F-002 tree](https://github.com/yildizib/engineering-skills-lab/pull/12#issuecomment-7660394588). T0 reused the approved model and Git profiles. T1 Developer: [issue #13](https://github.com/yildizib/engineering-skills-lab/issues/13), `feat/f-001-resource-guard`, sibling worktree `../engineering-skills-lab-f-001`. [Discovery evidence](t1-discovery.md) confirms availability only. T2 waits for the Architect to assess the path matrix and unresolved trust signals.

T0 adopted a shared Guard with thin adapters, a common v1 lock object and root, native-denial precedence and no agent-authored approval. Missing trust signals degrade the affected path. Distinguish fixture results from observed client behavior. Isolated probes only; no live credentials, settings, downloads, upgrades or pilots. T19 requires separate pilot authorization.

Developer measures and Tester independently verifies: decision logs expire after 14 days or at 8 MiB total per root, whichever comes first, excluding ownership and acceptance records. Report cold latency, 30 warm samples per case, p50/p95 and error counts. The 80% changed-production-line threshold applies overall; report counts and gaps by language including adapters and Python subprocesses. Reviewer checks measurement scope and QA evaluates evidence.

## Final acceptance

Pending. The candidate, Reviewer/Architect, Tester preliminary and final, CI, QA, criterion evidence, decision rationale, authorized delivery and resource closure will be recorded here.
