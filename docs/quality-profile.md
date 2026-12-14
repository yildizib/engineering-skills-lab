# Engineering Skills Lab — quality profile

Draft v2 · 2026-12-12 · Awaiting Architect validation. Sources: [README](../README.md), [quality gates](../agents/skills/agent-sdlc/references/quality-gates.md), [profile template](../agents/skills/agent-sdlc/assets/quality-profile.md). No root AGENTS.md or repository-defined CI workflow was found. The Developer rechecks remote required checks at delivery.

| Check | Method and environment | Evidence |
|---|---|---|
| Targeted development | For changed Python behavior at the repo root, `python3 -B -m unittest discover -s tests -p 'test_resource_guard.py'` or `test_install.py`; add relevant tests for new modules | Candidate, environment, command and result |
| Full verification | macOS/Linux, Python 3.9+; `python3 -B -m unittest discover -s tests`, `git diff --check`, `python3 -B scripts/resource_guard.py staged` for staged changes | Checks actually performed per environment; an empty-index test does not replace the candidate diff |
| Build and static checks | No separate build is defined in the current Python distribution. Determine packaging, type and installation checks for the new OpenCode adapter at T0. No repository-specific lint/format command was identified | A missing mandatory check blocks the gate |
| Coverage | At least 80% of changed production lines per the template; verify at T0 a measurement method including Python subprocesses and adapters | Numerator/denominator by language and unmeasurable code; do not count unmeasurable portions as passing |
| Independent acceptance | [F-002](features/F-002-agent-governance/plan.md#acceptance-scenarios) K1–K10: Tester exercises the flow with sample tasks and delivery records. For [K10](features/F-002-agent-governance/plan.md#k10--english-project-content), include user-language chat, English artifacts, issue #11, fresh installation, upgrade, and the negative case. [F-001](features/F-001-enforcement/plan.md) K1–K13: temporary HOME, fake resources, then an authorized real client | Evidence of version, candidate, decision, side effects and rollback |
| CI | If a mandatory job is defined, run it on the same candidate after Tester preliminary approval; if absence is verified, mark not applicable with rationale | Job link or check date and rationale |

<a id="model-kararları"></a>
## Model decisions

Repo: `yildizib/engineering-skills-lab`. Basic Memory: `main`, `Projects/Engineering-Skills-Lab/model-secimi.md`. OpenCode user approval: 2026-12-12. Catalog pricing unknown. Initial session Astra; actual reasoning not verified.

| Role | OpenAI model | Reasoning |
|---|---|---|
| Initial plan and tasks with user | GPT-6.3 Astra | medium |
| Post-plan PO and Architect | GPT-6.2 Sol | medium |
| Reviewer | GPT-6.2 Sol | low, medium if needed |
| Developer, Tester, QA | GPT-6.1 Terra | low, medium if needed |

For complex errors, conflicting evidence or an insufficient initial assessment, escalate to the approved medium level and record the reason. Request renewed approval for other changes.

## Work and Git authority

PO + at most three active subagents at once. The PO manages the plan, tasks, evidence references and product acceptance. The Developer performs technical checks, the Tester independent testing, the Reviewer code review, and QA quality assessment. The PO does not assume a missing role.

Git profile: user approval on 2026-12-12. The PO assigns local Git, task branches/worktrees, commits, issue creation/updates, push, PR and CI operations to a Developer of their choosing. Additional approval for F-002 and F-001: one issue per feature in its own phase, merge after acceptance, closure of the associated issue, and cleanup only of merged task branches/worktrees with no consumers. Protections and quality gates apply. Record: `Projects/Engineering-Skills-Lab/git-yetkileri.md`.

## Preparation

2026-12-14 — The PO is the sole writer of project Beads tasks, including [guarded cross-assignee closure](features/F-004-beads-sync/plan.md) for Lab tasks only after isolated validation, PO-confirmed completion, exact identity and current revision checks, and confirmation that the assignee mismatch is the sole obstacle. This does not extend to any other override or project.

2026-12-14 — F-004/T0: Developer verified local-data ignore protection in `engineering-skills-lab-f-004` and main `.beads/embeddeddolt` via `bd where --json`. Project-specific Serena activation unverified; local search fallback succeeded. MCP context varies by session. Verify each workspace before use; the current MCP catalog lacks exact external-reference lookup/creation and dependency removal. The PO performs those task operations directly on the verified main database. Use disposable isolated data for behavioral tests.

2026-12-12 T0a — Developer Terra, low requested. Serena Python active at repo root; Context Mode, RTK measurement, Basic Memory project access, ccusage offline report and Git ignore check succeeded. Some model prices are missing. Beads CLI `.beads/embeddeddolt` verified; MCP database `NOT SET`, use CLI until verified. Recheck in a new worktree.

RTK, Context Mode and Basic Memory access were observed during planning. User exception on 2026-12-12: the first Developer may only complete [shared tooling preparation](../agents/skills/agent-sdlc/references/shared-tools.md) and provide evidence. Architecture and development wait for this preparation. F-002/T4 corrects technical preparation left to the PO in the guide. Do not install in pilot projects or global settings.
## FIX-001 preparation

2026-12-14 — Developer verified the isolated `engineering-skills-lab-fix-001` worktree at `a240067`, main Beads database and local-data protections. `.agents` is the tracked link to `agents`, not local generated data. RTK, Context Mode, Basic Memory, Beads and ccusage were available. Serena activation unverified; local Markdown search fallback used. Existing gates apply.
