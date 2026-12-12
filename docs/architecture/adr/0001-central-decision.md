# ADR-0001 — Central decision and controlled execution

Status: Proposed · [F-001](../../features/F-001-enforcement/plan.md)

The three clients use separate permission flows. Two successful disk preflights can allocate the same capacity twice. A shutdown event does not guarantee process death either.

**Proposal:** Extend the existing Python Guard. Keep client-specific mapping in thin adapters. Static permissions enforce explicit prohibitions; dynamic evaluation must not expand existing permissions. Require a structured Guard invocation for privileged operations rather than automatically converting them to shell commands. Separate short record operations from long-running heavy-operation locks in a fixed, user-owned coordination root. Exceptions cannot lower central limits.

**Alternatives:** Three independent engines diverge. Hook-only control does not cover the duration of an operation. A persistent service and operating-system isolation could offer broader control but have high installation and maintenance costs; reconsider them if definite limits on invisible subprocesses become mandatory.

**Trade-off:** A support matrix and real-client experiments are required. There is no security boundary against arbitrary code running with the same user's privileges. If an adapter is not installed, continue protecting the others and make the uncovered path visible. For rollback, remove the Lab record and defer a transition that conflicts with active v1/v2 processes.
