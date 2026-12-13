# F-001 — Resource Guard: resource and quality enforcement across three clients

2026-12-12 · Phase 2. [Tasks](tasks.md) · [Profile v2](../../quality-profile.md) · [ADR-0001](../../architecture/adr/0001-central-decision.md) · [Current resource rules](../../../agents/skills/agent-sdlc/references/resource-management.md)

This is an inactive offline delivery; full F-001 acceptance and client activation remain open. The checked-in delivery record is an earlier discovery snapshot, not a current candidate or acceptance report.

**Owner scope decision — inactive offline delivery only:** Real-client validation and the live pilot are **SKIPPED**, not passed. They and their pilot-only observation and rollback steps are not prerequisites for this separate offline delivery, superseding the live-client and pilot prerequisites below for that delivery only. No client installation, production activation, live enforcement claim or full F-001 acceptance follows from this decision. Requirements for any later live rollout remain in force and need separate authorization.

## Boundary with F-002

Apply a focused-context approach to every assignment and recheck. For a reopened finding, start with the affected criterion, prior evidence, candidate diff and reproduction. Expand to related paths when the impact requires it. Preserve all mandatory checks and record what remains unverified.

[F-002](../F-002-agent-governance/plan.md) defines rules for models, roles, product acceptance and Git authority. F-001 technically enforces the same contract. The PO manages plan, task and acceptance records; it assigns technical experiments, installation, CI and Git writes to the relevant specialist. PO product acceptance does not replace specialist reports.

Check together the caller role the client can verify, parent work, tool, operation, target and authority scope. A PO plan update may pass; technical execution through source code, tests, terminal or MCP, and Git writes are denied. Authorization scope, candidate and quality gate are also mandatory for the Developer. A tool name or role label in user text is insufficient. If identity cannot be verified, report protection as `DEGRADED` and block critical action where possible.

Atomically reserve a slot before launch for the three-active-subagent limit in a PO's task tree. Release it if launch fails; reconcile actual state if cancellation is uncertain. Do not count agents invisible to the client as verified. The user-wide single-heavy-operation limit is independent of this count.

## Goal and scope

Reduce unnecessary duplication of SDKs, caches, builds and workspaces across projects for a developer using OpenCode, Codex and Claude Code on the same machine. Find reusable resources before asking repetitive permission questions. Protect data that does not belong to the project.

- **User-wide:** Authorized local clients share one budget. Activation is an explicit choice. There is no guarantee for terminals outside clients, other users, remote machines or remote CI.
- **Lab project:** Add quality ordering, candidate, ownership and delivery rules for clones linked to a trusted local record and verified worktrees. A repo file alone cannot change global authority. If a known Lab project's identity cannot be resolved, block actions requiring quality gates.
- **Trust boundary:** A hook evaluates the call visible to the tool. It cannot infer every side effect of a Makefile, later input to an interactive process or the actual role played by a general-purpose agent. Full isolation against arbitrary code running as the same user is not a goal.

## How decisions are made

1. Verify version, active mode, client/tool path, invocation and subagent identity, actual working directory, targets and source. Resolve project, parent work, candidate, role and evidence as needed. Do not trust only the first word of a command. For example, plain `git status` may use the fast path; `git status && make release` is not in the same class. Include RTK, directory changes, redirection, variables, scripts, MCP and nested tool calls in testing.
2. Preserve local client prohibitions and data protection. Check role/gate authority. Starting Tester early or triggering unapproved CI is prohibited even if an artifact is ready. Deny a supported heavy direct call and report the Guard path. Mentioning Guard in command text provides no exemption; a verified entry point and single-operation contract are required.
3. Separate the operation into side effects. For an output-only request, return `REUSE` if a verified result exists; do not skip required test, publication or CI steps. If the same production is in progress, `DEFER`. Do not reuse output with unknown identity or corruption. Do not reserve new build cost merely to read existing output.
4. Evaluate absolute prohibitions, capacity and uncertainties for remaining work. Use `DENY` for an unresolvable authority/reservation violation; `DEFER` for temporary capacity or operation conflicts. Do not request approval for a blocker the user cannot change. Use `REQUIRE_APPROVAL` only for resolvable cost/authority cases. Do not hold locks while waiting.
5. `UNKNOWN` is an intermediate result. Leave known read-only operations to the normal permission flow. Block high-risk uncertain calls in PROTECT and suggest diagnostics or narrowly scoped one-time approval; do not bypass unknown ownership, mandatory evidence or disk budget by approval. In STRICT, do not execute before mandatory classification is complete. Report `DEGRADED` if the client cannot explicitly deny.
6. `ALLOW` means only that Lab has no objection; do not bypass ordinary approval by explicitly allowing in the client. In a client without `REUSE` and `DEFER` support, stop the original call and communicate the reason; do not produce false success. Do not create an active polling loop.
7. Under reservation, the executor rereads identity, candidate, inputs, outputs, cost and approval. Re-decide on change. After the operation, verify actual exit, output and resources. A post-hook alone is not a source of success. Repeated delivery of the same event does not increment counters.

Decision record: contract version, unique request and associated operation identity, decision, reason code, scope, required next step, evidence reference, estimate confidence and applied outcome. Do not log passwords, environment dumps, raw commands, prompts or personal file paths. Prevent duplicate notifications; native client approvals remain in effect.

<a id="mantıksal-inceleme-ve-kabul-senaryoları"></a>
## Logical review and acceptance scenarios

Each row is an expectation to verify during implementation. Examples are not runtime results.

| Criterion | Conflict or boundary | Expected behavior and counterexample | Evidence owner / environment / stage |
|---|---|---|---|
| K1 — Scope and permissions | A project could relax a global rule; another hook could allow | Global deny + project allow → deny. A normal operation requiring user permission → normal permission flow. Unknown contract version, fake Guard name and combined command do not pass the fast path | Developer, temporary configuration/contract; Tester, each client/pre-CI |
| K2 — Concurrency | Two preflights may see the same free space | Two projects request simultaneously: only one starts; the other waits, then reuses if output is the same. SDK, large downloads and heavy Docker/build share **1** slot. Light tests **3**, emulator startup **1**. A heavy test is not counted twice; reads do not wait | Developer, multiprocess local experiment; Tester, two clients/pre-CI |
| K3 — Disk | A fixed band cannot override the percentage reserve | On each independent target `free − other active reservations − peak additional ≥ max(10 GiB, capacity × 5%)`. Equality passes, one byte less fails. On a 512 GiB disk, 35−24=11 GiB does not meet the 25.6 GiB floor. Do not count the same disk twice; separately verify Docker VM quota | Developer, fake disk/quota and processes; Tester, pre-CI |
| K4 — Download and approval | Counters per file or subtask conceal cost | 600 MB + 400 MB in a parent work item is within threshold, +1 byte requires approval. New SDK/platform, emulator image, global upgrade/package, unknown heavy installation and expensive isolation require separate approval. No download if the same version is already suitable | Developer, fake package manager; Tester, session handoff and simultaneous request/pre-CI |
| K5 — Environment and retry | One cache does not suit every project; permission failure does not justify downloading | Share compatible native cache/SDK. If version or ABI is incompatible, use a verified separate environment; no copy per worktree. Do not retry deterministic errors on the same input. For transient network failures, at most two additional attempts including tool-internal attempts; no automatic extra retry if the counter is unknown | Developer, fake tools; Tester, two agents on the same work/pre-CI |
| K6 — Artifact | The same commit may produce different outputs | Fingerprint source and local inputs, lockfiles, toolchain, platform, flavor, flags, effective environment, build scripts and image digest; verify actual checksum/image ID. Changed input or corrupt output → reassess. Test result is separate evidence | Developer, file and Docker simulation; Tester, controlled real tool/pre-CI |
| K7 — Failure and recovery | A shutdown hook may not run; a child process may survive | Test cancellation, timeout, parent process death, PID reuse, disk exhaustion and corrupt records. Do not delete or start a second heavy operation while a consumer is active or uncertain. On next startup reconcile only open Lab records against actual processes | Developer, temporary processes; Tester, interrupted client/pre-CI |
| K8 — Smart maintenance | Age, label and ignore do not establish ownership | Preview deletion first. Clean only proven Lab temporary resources with no consumers and expired retention obligations. Preserve tracked `test/coverage`, symlink-swapped targets, user files, open/unmerged PRs, active worktrees, volumes and shared caches | Developer, temporary Git/Docker scenarios; Tester, cleanup and second run/pre-CI |
| K9 — Client coverage | A documented API may not be installed or reliable | For every version and tool path test allow/deny, absent/crashing/timed-out hook, user cancellation, subagent, MCP and existing permission interaction. In denial experiments a harmless marker file must not appear; in allowance experiments it must appear exactly once | Developer, isolated client experiment; Tester, fixed candidate + real client/pre-CI |
| K10 — Installation | Global and project hooks may run twice | Preserve existing settings and hook order. Second installation produces no diff. Preserve user inputs after partial writes, version transitions, concurrent user changes, rollback and uninstall. Do not delete an active runtime | Developer, temporary HOME; Tester, before/after diffs and restart/pre-CI |
| K11 — Quality | Early CI, false PASS or an old candidate could open a gate | Test every denial and valid path in the gate table below. No PASS if role, independence or candidate cannot be verified. Exercise known direct and MCP calls separately | Developer, fake project and CI records; Tester, controlled client/pre-CI; QA, same candidate/final |
| K12 — Observation and reporting | OBSERVE could itself clean up or double-count | The new layer only records decisions; no command modification, blocking, reservation or deletion. Existing v1 and role contracts continue. Distinguish estimates, measurements and unknowns. Rotate logs after 14 days and by size limit; active ownership and acceptance evidence are not logs | Developer, simulated clock/disk and pilot installation; Tester, performance, privacy and pilot evidence |
| K13 — Role and capacity | Wrong role, fourth agent or alternative tool path could bypass authority | PO may write product records, not perform technical operations. An authorized Developer may open a PR but cannot merge without permission. If two concurrent requests race for the last slot, only one starts. A call of uncertain identity gains no authority | Developer, adapter and race experiments; Tester, isolated client/pre-CI; QA, coverage gaps |

### Budget, maintenance and identity details

- `<10 GiB`: stop heavy work; `10–<25`: defer work involving downloads, evaluate verified offline work with a reservation; `25–<50`: caution; `≥50`: normal. Always apply the band together with the reservation. Account for peak simultaneous space occupied by archives, extraction, intermediate files and outputs. Do not subtract measured use from the reservation twice. Monitor actual space during long operations and stop new allocations; apply controlled stoppage only to your own work that can be safely cancelled. This is not a filesystem quota.
- Download limit **1 GB = 1,000,000,000 bytes**; disk unit GiB. Scope: project + parent work; it does not reset when session or worktree changes. For non-Lab sessions without a trusted parent work item, record the request group; do not present cross-session totals as verified. Atomically evaluate known transfer + reserved remainder. Preserve transferred amount on cancellation. Do not count unknown as zero. Do not give a blank check to unbounded uncertain installation; first establish target and peak limit.
- Obtain approval through user interaction; bind it to project, work, operation, target/version, upper cost, duration and single use or remaining budget. An approval record written by the agent itself is invalid. Ask again if the target changes while awaiting approval. After rejection do not repeat the same request from another client. Block work if no verified channel exists.
- v1 coordinates through `flock` under the same root. Different `ENGINEERING_SKILLS_LAB_HOME` roots or older running versions may create split locks. Do not claim user-wide protection without verifying the same coordination domain. Preserve the current lock during migration or wait for active work to finish. Do not wait for a long-operation lock while holding the short record lock. Explicitly reject nested Guard calls instead of deadlocking.
- Smart maintenance examines a limited number of open records at task closure and in the next session. Immediately before deletion, reverify target identity, real path, usage and evidence retention status. Docker labels are an aid; no global prune, general `git clean` or forced removal. Remove temporary containers, intermediate outputs and Lab runtime only under safe conditions. Worktree and local branch cleanup requires authorized delivery, merge, clean contents (including untracked and ignored user data), no consumers and externally retained evidence. A remote branch requires separate authorization. When uncertain, retain and record an owner.

### Quality-gate truth table

| Condition | Permitted next step |
|---|---|
| Developer working | Targeted checks; still use Guard if resource cost is heavy. Independent Tester and full build do not start |
| Integrated fixed candidate | Reviewer and Architect if risk warrants. Independently verify role, task, commit, unchanged inputs, evidence and result together |
| Review PASS | Full build or verified artifact. Give a reason if there is no build; link the relevant job if possible only in CI |
| Local build condition complete | Independent Tester pre-CI. Stop on local criterion FAIL/UNKNOWN. If all are in CI, Tester verifies the candidate and work plan |
| Tester preliminary approval | Mandatory CI only for this candidate after current approval. If push triggers it automatically, check the known path in advance. An external early run is not accepted; if it cannot be rerun, it is a blocker |
| Required CI evidence or verified not applicable | Tester concludes every criterion. An overall green result alone is insufficient |
| Tester final PASS and all mandatory evidence | Single feature QA → PASS → PO acceptance → authorized delivery → resource closure |
| Code or effective input changed | Return the new candidate to Review. If only a missing evidence link is completed, verify the same candidate and time; if pre-CI testing was rerun, renew preliminary approval and dependent CI |

`tasks.md` is work status, not approval by itself. The text `PASS`, an agent name or local JSON is insufficient. If provenance and evidence references of independent delivery cannot be verified, mark the technical gate unverified. Keep runtime records outside the repo to avoid changing the candidate; do not put tracked delivery documents into an endless approval loop by changing candidate identity. If delivery content changes, review again.

### Client experiments and rollout

| Version examined | First path to try | Boundary to verify especially |
|---|---|---|
| [OpenCode 2.5.1](https://opencode.ai/docs/build/plugins/server) | V2 `permission.evaluate` decision, `execute.before/after` tool events | Custom subagent permissions, automatic approval, Code Mode, plugin loading failure and session events |
| [Codex 0.175.0](https://developers.openai.com/codex/hooks/) | `PreToolUse`, `PostToolUse`, `onFailure: block`, `Agent` | Trust, `write_stdin` and hosted tool gaps, `Interrupt`/`SessionEnd` limited to the main session |
| [Claude Code 2.1.236](https://code.claude.com/docs/en/hooks) | `PreToolUse`, `PostToolUseFailure`, `Agent`, subagent events | ≥2.1.295 for blocking on command hook failure, ≥2.1.335 for `Interrupt`. Updating requires separate authorization; these features are not verified on the current version |

1. At T0 design the smallest blocking experiment in an isolated profile. Do not mark documented support `VERIFIED` without an authorized real experiment. `doctor` must separately report support, installation, activity, latest experiment and gap for client/version/tool. Invalidate relevant evidence if version or settings change.
2. Execution and recovery core → OpenCode → Codex and Claude → rollback → quality gates → integrated candidate. Testing all modes in an isolated environment before distribution is mandatory. Do not touch installed user settings with the default installer. Stop without writing on invalid configuration or one that cannot be safely merged.
3. With separate permission, OBSERVE on Mirror Line and Go Car. Record before/after latency, false denial/missed risk, hook conflicts, repeated downloads, build/reuse, peak disk, retained/cleaned resources and unknowns. Do not test by deleting real data or downloading an SDK. Log size ceiling and performance measurement method are decided at T0.
4. PROTECT is the normal-use goal only for paths that have passed real deny/allow and rollback experiments. Do not promote a path while a critical escape, data-loss risk or false denial remains unresolved. STRICT is optional; do not activate it if a mandatory path cannot be verified. Rollback: put the relevant adapter in OBSERVE or remove only the Lab integration, verify previous permissions, and preserve active work and ownership records.

## Planning outcome

The first version has no additional service, automatic shell rewriting or global cache cleanup. Dynamic CPU/RAM-based limits are deferred until after measurement. For unsupported technology, skip reuse rather than generating an automatic fingerprint. Architect input, real-client experiments, approval-channel reliability, v1 transition and coverage measurement remain open verification points. Without external pilot permission, wait; do not count the pilot as successful.
