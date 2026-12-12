# Resource management — all roles

Apply even when invoked alone. PO coordinates scope, consumers and transitions. Include the existing environment's logical identity, sharing boundary, delivery candidate and required resources in assignments. Sessions under the same user and Lab root share a budget. User permissions, data protection, machine limits and mandatory project checks all apply. Project/task boundaries may narrow these; on conflict do not skip a check, report the blocker.

## Starting work

1. **L0:** First read the scope and relevant manifest, lock, wrapper, version and CI definitions. Do not start SDK, Docker, emulator or a full disk scan for read-only work and documentation. [Shared tools](shared-tools.md) applies to Lab tool preparation.
2. **L1:** Verify a tool only when actually needed. Check shared current discovery results, existing system installations, version managers (FVM, mise, SDKMAN etc.), managed versions if any and ongoing installations. Check files and paths first; even a version query may trigger a download. Verify compatibility of version, permissions, platform, trust domain and concurrent access.
3. **L2:** Use `audit` only on request for a comprehensive audit or for disk problems. Measure project, Git objects, worktrees, Docker/BuildKit and relevant native stores separately. If needed inspect AVD/snapshots, Xcode/Simulator, Pods, SwiftPM, Playwright, package stores and daemon logs too. Do not assume old installations belong to the Lab.

## Sharing and recovery

- Use existing resources in place. Share compatible read-only/versioned SDKs. Prefer Dart bundled with Flutter. Use the tool-supported cache, lock and incremental build mechanisms for Gradle, Pub, npm/pnpm, Maven, NuGet, pip/uv, Cargo, Go and similar tools. Do not assume writable cache compatibility across host/container or trust domains. Do not share credentials.
- Separate project-specific `.dart_tool`, virtual environments, generated source and build outputs as needed. Isolate test data by task/run. Do not create `HOME`, `GRADLE_USER_HOME`, `PUB_CACHE`, SDK copies or global caches inside the repo per worktree. Do not upgrade an existing SDK; install the appropriate version alongside it if necessary.
- Do not routinely run `clean`, `precache`, `--no-cache`, `pull`, dependency refresh or environment reset. Identify the missing input. On permission, sandbox, lock, port or network errors verify owner and cause; do not switch directories to redownload. Do not retry under the same conditions. For a transient network error allow at most two additional attempts including tool-internal retries; resume where possible. Hand off attempts and blockers.
- Obtain user approval first for a new SDK/platform, emulator image, global upgrade, shared cache reset, downloads totaling over 1 GB or heavy installation of unknown size. Resolve normal locked dependencies within budget. For a genuine isolation exception record rationale, cost, owner and removal condition.

## Resource Guard v1

`G="${ENGINEERING_SKILLS_LAB_HOME:-$HOME/.engineering-skills-lab}/bin/resource-guard"`; first verify API 1 and access with `"$G" doctor`. `discover` finds installed commands without running them. Do not start Guard if unnecessary for light work. For heavy builds, SDK preparation and large downloads use `run` in the same root:

```sh
"$G" preflight --peak-gib 6
"$G" run --task F-012/T3 --peak-gib 6 -- ./gradlew assembleDebug
```

In this example replace 6 GiB with estimated **peak additional** space including downloads, extracted data, intermediate outputs and artifacts. Specify additional existing targets with `--volume`; do not count the same capacity twice. Verify Docker VM quota separately. Apply normal, caution, low (<25: defer large downloads), critical (<10: stop heavy work) policies at the 50/25/10 GiB starting bands respectively. Preserve the greater of percentage and absolute floors. Also assess memory pressure, CPU load and needs of non-participating processes. Measure again during execution; an estimate is not a quota.

`run` is an exclusive reservation for one heavy process. On conflict do not create a waiting agent or another environment; reassess need and validity after the existing process finishes. The same limits apply even to targeted builds if heavy. It does not automatically lock CI, daemons or other users outside Guard. If Guard is unavailable, reads and light work may continue; defer installation, large downloads and automatic cleanup. A heavy build may run only with equivalent capacity and coordination checks.

Add `--download` for downloads. For a command that only produces output, `--artifact <file>` or `--image <tag>` may be supplied together with `--fingerprint <64 lowercase hex characters>`. Do not use these options if a reliable SHA-256 cannot be generated from the candidate and all build inputs. When the actual output digest and fingerprint match, the entire command is skipped; do not attach side effects such as tests/CI to that command. Do not infer that tests ran from artifact reuse.

## Ownership

Record locally, with task ID, resource type, real identity, creator, consumers, sharing boundary, lifetime, validity and removal condition. Guard tracks its own runs; verify the actual state of external resources through Git, Docker or the operating system. At every stage release, transfer, share, retain with a reason or clean up. Do not delete a transferred resource before a new consumer accepts it. Preserve it on lost records, ambiguous ownership or active use. Do not write machine paths, environment dumps, tokens or secret build arguments to shared documents.

Register, for example, with `"$G" resource create --kind worktree --identity <actual-path-and-creation-id> --task F-012/T3 --scope project`. Types: worktree, docker, artifact, service, environment, temporary. For the same type/identity a new consumer uses `join`, the old owner `transfer --to <clone-id>:<task>`, and a departing consumer `leave`. `retain`, `pending`, `cleaned` only record disposition. `cleaned` requires evidence of actual removal. `status` gives open records and `report` the relevant clone summary.

Apply details of [quality gates](quality-gates.md), [Docker](docker-management.md), [Git hygiene](git-hygiene.md) and [closure](resource-closure.md) only when needed.
