# F-001 T1 — isolated discovery

2026-12-13. Discovery only; no implementation or acceptance claim.

## Baseline and authorization

- Issue: https://github.com/yildizib/engineering-skills-lab/issues/13.
- Branch: `feat/f-001-resource-guard`; base: `55657bd66e81181735733943fc7e7e8a4a774d7d`. Its tree `0c70d128dc53037c59fadc916062c6789e5bf33b` equals accepted F-002 `dcc2b6b3014d45f4b3228cbc696e088d736968f8`.
- T0 defaults supplied in assignment: same v1 root/lock; native denial wins; agent-written approvals invalid; decision logs per root limited to 14 days or 8 MiB total, whichever comes first; cold plus 30 warm measurements, p50/p95 and errors where measurable; changed production coverage at least 80% overall, with per-language counts.
- Quality profile is still marked draft and ADR-0001 proposed. The assignment reports T0 approved; neither document was changed to imply a separate approval.

## Client evidence

Each executable was run with `--version` and `--help` in a fresh disposable project, HOME, XDG config/cache/state and TMPDIR, a minimal environment without inherited credentials, and HTTP(S)/ALL proxies pointing to `127.0.0.1:9`. No prompt, external model request, connected MCP server, existing user settings, download, upgrade, or pilot was used. The disposable directory was removed after the run.

| Client | Executable | Version observed | Actual client behavior established |
|---|---|---|---|
| OpenCode | `/opt/homebrew/bin/opencode` | `opencode v2.5.1` | Version and help exit 0; help describes `--auto` as auto-approving permissions not explicitly denied. This is help text, not a precedence test. |
| Codex | `/opt/homebrew/bin/codex` | `codex-cli 0.175.0` | Version and help exit 0. |
| Claude Code | `/opt/homebrew/bin/claude` | `2.1.236 (Claude Code)` | Version and help exit 0. |

For **all three versions**, native-deny precedence, allow/deny marker outcomes, explicit approval provenance, trustworthy role identity, hook absence/crash/timeout, cancellation, direct tool interception, MCP and nested/subagent visibility are **UNKNOWN**. No model-driven tool invocation was attempted: the authorized constraints prohibit external model requests and active client connections, and no offline local client execution path was established. Thus no client allow marker or deny marker was generated. The effective protection coverage and verified approval channel are **DEGRADED/unverified**, not a PASS. Documentation and help output are not client execution evidence. Client paths require further authorized, isolated experiments before promotion; no version update is authorized.

## Coverage and packaging discovery

- macOS system Python: `/Applications/Xcode.app/Contents/Developer/usr/bin/python3`, 3.9.6; `coverage` module unavailable in that interpreter. No coverage package was installed.
- A disposable standard-library `trace --count --coverdir` fixture explicitly instrumented both its Python parent and child subprocess. Exit 0; marker contained `one`; both `parent.cover` and `child.cover` were generated. This demonstrates an instrumented fixture only: ordinary subprocesses are not automatically covered, aggregation and changed-executable-line mapping remain to be engineered and verified. The fixture was cleaned.
- Node `v26.8.2` and npm `11.19.1` are available; Node help exposes `--experimental-test-coverage` and `NODE_V8_COVERAGE`. No `tsc` executable was found on the probe PATH. No adapter, TypeScript project, packaging or isolated-install check has been established; V8 source mapping and cross-language changed-line aggregation remain unverified. A future adapter must establish offline-resolvable compiler, packaging, type checks and isolated install/rollback checks, without counting missing instrumentation as coverage.
- No production code changed, so there are no changed production lines or meaningful production coverage percentages in this discovery.

## Remaining T1 limitations

The marker-based real-client matrix, measurable latency (cold plus 30 warm samples), role/approval authenticity, native deny precedence, hook failure and cancellation handling, and direct/MCP/nested coverage remain open. No PROTECT or STRICT capability may be inferred from version/help output. If an offline invocation or local fake provider is later established, record exact settings, version, exit, marker count, failure mode and cleanup separately for every tool path; do not treat its fixtures as production behavior.

## Independent measurement discovery — 2026-12-13

Scope: offline toolchain and synthetic fixtures only. No client was invoked and no network connection, installation into user settings, product implementation, or Git mutation was performed. Fixtures, their HOME, npm cache, package archive, consumer installation and raw coverage were created under disposable directories in the approved temporary root and removed after each experiment. Commands below describe fixture paths relative to the disposable project unless otherwise stated.

### TypeScript and source mapping

- A pre-existing compiler was found at `/opt/homebrew/lib/node_modules/flowise/node_modules/typescript/lib/tsc.js`: `node /opt/homebrew/lib/node_modules/flowise/node_modules/typescript/lib/tsc.js --version` returned `Version 5.9.3`. It is an incidental dependency of another installed package, not on `PATH`, not declared by this project, and not a reproducible or approved project dependency. No compiler was installed. The F-001 worktree has no `package.json`, `tsconfig.json` or local `node_modules`.
- On a six-line synthetic `guard.ts`, `node <compiler> --strict --noEmit --target ES2020 --module commonjs guard.ts` passed, followed by `node <compiler> --target ES2020 --module commonjs --sourceMap --inlineSources --outDir dist guard.ts`. Both exited 0. The emitted source map identified `../guard.ts` and contained original source text.
- `node --enable-source-maps --test --experimental-test-coverage guard.test.cjs` ran one passing test and reported `guard.ts` at 83.33% lines, with original TypeScript line 5 uncovered. Raw `NODE_V8_COVERAGE` JSON separately contained the generated JS function ranges, a zero-count range for the unexecuted branch and a source-map-cache entry. This is evidence that mapping is feasible for this small fixture, **not** evidence that a future adapter or its changed executable lines are covered.
- Important negative case: adding `--test-coverage-include=guard.ts`, or `--test-coverage-include=dist/guard.js`, produced an **empty** file table yet an `all files` value of 100%. Both runs exited 0. Reject empty reports explicitly; do not interpret that summary as coverage. The six-line Node percentage also includes source lines according to Node's own accounting and is not a validated changed-executable-line denominator.

### Packaging and isolated installation

- A dependency-free synthetic CommonJS package with a `files: ["dist"]` manifest was packed using `npm pack --offline --ignore-scripts --json` (npm 11.19.1, exit 0). The returned file list contained only `package.json`, `dist/guard.js` and `dist/guard.js.map`.
- `npm install --offline --ignore-scripts --no-audit --no-fund --prefix <temporary-consumer> <fixture-tarball>` exited 0 using a disposable npm cache. A separate `node -e` loaded the installed package from that consumer and verified both exported-function outcomes; exit 0.
- These are concrete **fixture** checks, not OpenCode plugin packaging or installation verification. Once the actual adapter and its manifest exist, run its project-defined strict type check, offline build and `npm pack --offline --ignore-scripts --json`; inspect archive contents and then install the exact archive into a fresh isolated consumer with the command above. Check dependency availability without network and verify the actual package exports and required assets. A real OpenCode isolated plugin-load/install/rollback check must be designed against the chosen API and separately authorized client experiment; neither package loading by OpenCode nor installer idempotence is established here. `--ignore-scripts` deliberately cannot validate required install scripts.

### Python subprocesses and changed-line accounting

- System Python `/Applications/Xcode.app/Contents/Developer/usr/bin/python3` 3.9.6 has no `coverage` module. In a disposable fixture, `python3 -m trace --count --missing --coverdir cover parent.py` explicitly launched its child as `sys.executable -m trace --count --missing --coverdir cover child.py`; exit 0. Both `parent.cover` and `child.cover` existed. The child report marked the untaken return line `>>>>>>`. Python subprocesses not explicitly instrumented are not covered by this experiment; adapters, shell-launched Python and arbitrary production subprocesses remain unverified.
- A synthetic changed-line set `{2, 3, 4}` was intersected with executable line numbers obtained recursively from Python 3.9 code objects using `dis.findlinestarts`; `trace` count prefixes showed lines 2 and 3 executed and line 4 missed: **2/3**, fixture only. Bytecode line attribution can differ by Python version and optimization and must not be presented as an established equivalent of a mature coverage tool.
- Proposed candidate-bound accounting: obtain added/modified new-side production line numbers from `git diff --no-ext-diff --no-renames --unified=0 <base> <candidate>`, parse hunk offsets, and intersect each file with a validated language-specific executable-line map and executed-line set collected for that exact candidate. Exclude tests and non-production files explicitly; report changed executable lines hit/total per language and sum the numerators and denominators for overall coverage. Count unexecuted changed executable lines in the denominator, including files never imported; do not average file or language percentages, count fixtures, or silently omit unmeasurable changed code. Deletions have no new-side line. A zero denominator is not an automatic PASS.
- **Open gaps:** robust diff parsing, unloaded-file executable maps, coverage merging across subprocesses, JS/TS mapped per-line hit data, V8 range-to-source handling, generated or multiline code, and proof of the combined >=80% calculation are not implemented or validated. The synthetic results do not satisfy the production coverage gate.

## Client isolation gate — 2026-12-13

**Decision: blocked before client startup.** The assignment required a demonstrated per-process boundary allowing only owned loopback fixtures and preventing access to active services, real configuration, credentials, user data and machine-level settings. Network controls alone are insufficient. No OpenCode, Codex or Claude process was started during this isolation gate; no model endpoint, client API, hook or marker was exercised.

- Host reported macOS 27.2.1; `/usr/bin/sandbox-exec` exists. Tests used disposable directories and listeners owned solely by the test, a minimal process environment, and no elevated privileges. No external endpoint was contacted.
- A first network profile using `(remote ip "127.0.0.1:<port>")` failed to compile: `host must be * or localhost in network address` (exit 65). Replacing it with `(remote ip "localhost:<port>")` under `(deny network*)` allowed a control process to connect to the one owned IPv4 listener, while a second owned IPv4 listener and an owned Unix socket both failed with `PermissionError`, errno 1. A synthetic protected-file read was denied. This demonstrates those specific outbound controls, **not** complete isolation, server binding, IPv6 behavior, or client operation.
- A stricter profile denying all file reads and writes by default, then allowing reads only under `/usr`, `/System`, `/opt/homebrew`, `/dev` and the disposable allowed directory, excluding `/opt/homebrew/etc`, and allowing writes only in that disposable directory and `/dev/null`, did not reach its controls: both `/usr/bin/python3` and `/opt/homebrew/bin/node` terminated with return code `-6` and no diagnostic. The exact missing runtime permission was not established. Therefore no filesystem or combined boundary PASS is claimed.
- A separate, less restrictive profile allowed default reads while denying `/Users`, `/Volumes`, `/Library`, `/private/etc`, `/opt/homebrew/etc` and a synthetic protected directory, with writes denied except to the disposable directory and `/dev/null`. `/usr/bin/python3` exited 69 before running the controls, reporting that the Xcode license agreement could not be verified in this isolated context. The license was not changed or accepted. Even if it had started, this denylist was not shown to exclude all other user data or machine settings, so it would not meet the assigned boundary without further work.
- All owned listeners and temporary fixtures were closed and removed. The failed controls are not client denial evidence. No broadening of permissions was attempted merely to obtain a result.

| Installed client and requested path | Expected authorized experiment | Observed result and gate |
|---|---|---|
| OpenCode 2.5.1: private `/api/session` and `/shell`, then local-fixture `/prompt` | Permit/permit creates one marker; Lab deny and native deny create none with corresponding decision evidence | **NOT RUN / UNKNOWN:** combined filesystem, outbound and private-server boundary not verified. No session was created. |
| Codex 0.175.0: trusted temporary `CODEX_HOME`, local Responses SSE | Same marker and decision matrix | **NOT RUN / UNKNOWN:** combined boundary not verified. No Codex process or fixture protocol started. |
| Claude Code 2.1.236: `--print`, isolated settings, strict empty MCP, local streaming messages | Same marker and decision matrix | **NOT RUN / UNKNOWN:** combined boundary not verified. No Claude process or fixture protocol started. |

For each client and path, role and approval provenance, absent/failing/timed-out hooks, cancellation, direct tool interception, MCP and nested visibility remain **UNKNOWN**, and effective coverage remains **DEGRADED**. No native deny, Lab deny, allowance or cancellation can be inferred from isolation-control failures. Further work must first establish and verify a functioning default-deny filesystem boundary, owned fixture-only outbound access and, for OpenCode, fixture-only private server binding, without changing system settings or using live services.
