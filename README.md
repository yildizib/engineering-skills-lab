# Engineering Skills Lab

Open this directory as the project root in Codex. Role files are in [agents/skills](agents/skills). The `.agents` path used by Codex reaches the same directory tree through a symbolic link. For one role, use `$mimar Review this API change`; for the whole team, use `$agent-sdlc Plan the customer assignment feature in the CRM.`

## Installation in a selected project

On macOS or Linux with Python 3.9+, run from the local Lab clone:

```sh
./install.sh --project ~/Projects/crm
./install.sh --project ~/Projects/crm --agent codex
./install.sh --project ~/Projects/crm --agent claude-code --agent opencode
```

The target directory must already exist. Default installation covers all three tools. The script can also be called by its absolute path from another directory. Six roles, delivery and quality profile templates, and the shared delivery contract are copied to the target project. Start a new session in that project.

| Tool | Team flow | Single role |
|---|---|---|
| Codex | `$agent-sdlc Plan customer assignment in the CRM` | `$mimar Review the assignment contract` |
| Claude Code and OpenCode | `/agent-sdlc Plan customer assignment in the CRM` | `/mimar Review the assignment contract` |

Codex and OpenCode share roles under `.agents/skills/`. Claude Code uses `.claude/skills/`. OpenCode short commands are under `.opencode/commands/`. Claude Code and OpenCode use their own model settings.

After updating the Lab clone, repeat the same installation command. The installer compares files for selected tools against the `.engineering-skills-lab.json` record in the project root. It reports paths that conflict with existing roles, commands of the same name or local edits. An update removes files removed from the package and unmodified locally in the selected target. If installation is interrupted, rerun the same command. The installer completes the pending recorded operation and stops at any file changed in the meantime, reporting its path. The installation record remains local; each user runs the Lab installer in their own project copy.

### Working with shared tools

To add roles and the [shared tools guide](agents/skills/agent-sdlc/references/shared-tools.md) to a new project, run `./install.sh --project ~/Projects/crm --agent codex --agent opencode`. To update an existing Lab project, update the Lab clone and repeat the same command with the clients selected for that project.

Project installation distributes the guide. Serena, Context Mode, RTK, Beads, Basic Memory and ccusage are supplied by the user's environment. In a new session, agent-sdlc checks access during initial planning and tells specialists the relevant tool and working directory.

The installer protects local paths `.rk`, `.rtk`, `.serena`, `.beads`, `.beads.gate.lock*`, `.agents`, `.codex`, `.opencode`, `.claude`, `.engineering-skills-lab` and `.engineering-skills-lab.json` in `.gitignore`. It narrows the scope in shared client directories and reports sharing conflicts. Apply the [Git hygiene](agents/skills/agent-sdlc/references/git-hygiene.md) check for existing tracking, custom cache, technology and Docker rules.

**[Delivery order](agents/skills/agent-sdlc/references/quality-gates.md):** PO + Architect → Developer targeted checks → integration and fixed candidate → Reviewer (Architect if risk warrants) → full build or valid artifact → independent Tester preliminary approval → mandatory CI → Tester final → QA → final acceptance → authorized delivery → [resource closure](agents/skills/agent-sdlc/references/resource-closure.md). Parallel development is possible; agents, environments or operations for the next stage are not started early.

### Resource Guard (macOS / Linux, Python 3.9+)

The installer installs an executable helper once per user **outside** the selected project. Use the same trusted absolute `ENGINEERING_SKILLS_LAB_HOME` directory across all clients (default `~/.engineering-skills-lab`; the parent must exist). PATH is not changed. `bin/resource-guard` points atomically to a content-hashed `runtime/v1-*.py` version. Retain the old version until running tasks finish. When migrating from a previous version, rerun the same installer with the selected clients; old caches and worktrees are not automatically claimed.

```sh
G="${ENGINEERING_SKILLS_LAB_HOME:-$HOME/.engineering-skills-lab}/bin/resource-guard"
"$G" doctor
"$G" discover
"$G" inspect
"$G" preflight --peak-gib 6
"$G" run --task F-012/T3 --peak-gib 6 --scratch -- ./gradlew assembleDebug
"$G" status
"$G" report
```

`audit` scans allocated bytes of possible local outputs in the current tree and summarizes Git status; a name match is not a deletion recommendation. `status` shows open records across the user account, and `report` summarizes the clone. `run` passes through command output and writes JSON on the last line. On conflict it exits without running. Use `--download` for downloads and `--volume /existing/path` for additional disks. `config/resources.json` is optional: `{"min_free_gib": 10, "min_free_percent": 5}`. Enter peak additional usage including extracted files. This is a preflight and cooperative lock, not an operating-system quota.

Only for production commands, `run` options may include `--artifact relative/file` **or** `--image local:tag` together with `--fingerprint <64-lowercase-hex>`. Generate the fingerprint from the [candidate and all build inputs](agents/skills/agent-sdlc/references/quality-gates.md); do not use only a commit/tag. If inputs and the actual file SHA-256 / Docker image ID match, the command **does not run**. Do not attach tests, CI or additional side effects to this command. Separately verify the identity of unchanged output on first registration. See the [Docker guide](agents/skills/agent-sdlc/references/docker-management.md) for Docker daemon and native builder behavior.

Record a resource you created with `resource create --kind docker --identity <context-and-immutable-ID> --task T1 --scope project`. T2 uses `join` with the same kind and identity, and T1 hands it over with `transfer --to <project>:T2`. `leave`, `retain`, `pending` and `cleaned` are record operations; use the last only after actual removal is verified. The identity is hashed locally. Give a recreated resource a new generation identity.

After `cleanup --run <run-id> --dry-run`, `--apply` on the same command removes only a completed, empty TMP directory created by Guard and belonging to the same clone. Nonempty directories, processes outside the API, Git and Docker cleanup are governed by the [role contract](agents/skills/agent-sdlc/references/resource-management.md). No system hook is installed to block commands outside Guard or external CI.

As Product Owner, the main agent opens the work record, prepares the plan with the user and manages tasks and corrections. The Developer owns code and integration, the Tester independent behavioral tests, and the Reviewer code review. QA assesses adequacy of quality evidence, regression risks and release readiness; it works at feature/fix and planned-release level, not on every subtask. The main agent does not take over these responsibilities. It makes the final acceptance decision using Tester evidence, the Reviewer's report including architectural input, and QA's assessment. In every planning effort, it first obtains the Architect's opinion, then clarifies the plan and divides the work into subtasks. Specialist roles are independent of programming language and technology stack.

### Shared engineering memory

The [memory guide](agents/skills/agent-sdlc/references/memory.md) defines General, Projects, Learning and Research areas in Basic Memory main. Project decisions and model approvals are bound to their own project scope. Specialists selectively use relevant general knowledge and past learnings.

## Role models

The PO first presents the user with an editable model and reasoning table using [project model selection](agents/skills/agent-sdlc/references/model-selection.md); it does not assign specialists without explicit final approval. It then delegates tool activation and project/worktree local data verification to the authorized Developer. The approved decision is stored in the project quality profile and Basic Memory. For subsequent work, an appropriate approved profile for the same project and client is reused without asking again. A role file alone does not change the model of a running session. Apply the [governance guide](agents/skills/agent-sdlc/references/governance-and-git.md) for product questions, role boundaries and separate Git permissions.

## Phases and work records

In the target project, `docs/plan.md` is the product roadmap. It contains each phase's goal and completion criterion. Follow the phase link to the main work items in `docs/tasks.md`, then to each item's plan and detailed tasks.

- New feature example: `docs/features/F-012-reservation-cancellation/`. The main agent prepares the plan with the user, consults the Architect and then writes detailed tasks in the item's `tasks.md`.
- If an open feature does not meet an acceptance criterion, reopen the task in the same directory. For a later-reported bug in an accepted feature, open for example `docs/fixes/FIX-003-room-occupied-after-cancellation/`. The fix plan links to its source feature and is tracked in its own delivery phase on the main list.
- Each item's `delivery-record.md` contains evidence, the main agent's handoff note and the final acceptance decision. Link old work to its existing files. [Delivery record template](agents/skills/agent-sdlc/assets/delivery-record.md)
- Task statuses: Waiting, In progress, Ready for integration, Blocked, Completed. Read legacy Pending as Waiting; the check result PENDING is separate. An integration-ready source delivery may be merged; it is not complete until pending combined checks are evidenced.
- Specialists report tasks, commits, checks, evidence and open points using the [shared delivery contract](agents/skills/agent-sdlc/references/delivery-contract.md).

## Quality profile

During initial planning the Product Owner and Architect create the target project's `docs/quality-profile.md` from the [quality profile template](agents/skills/agent-sdlc/assets/quality-profile.md) or update the existing profile. It records build and test commands, formatting/lint, coverage calculation, mandatory CI, test environments and project-defined security/performance/release checks. Installation does not create or overwrite an existing project profile. The profile does not relax the minimum requirements of role skills.

## Architecture documents

The Architect summarizes the target project's components and data flow in `docs/architecture/README.md`. Its decision index links to records under `docs/architecture/adr/` with their statuses. Feature and fix plans link to the relevant decision. When a new decision supersedes an old one, each record links to the other.
