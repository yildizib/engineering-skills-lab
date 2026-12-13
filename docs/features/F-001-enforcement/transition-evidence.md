# Offline transition evidence boundary

This is not launcher activation. `resource_guard.require_verified_transition()`
remains unconditionally closed. The offline preparation journal cannot open it.
Tests substitute verifier dependencies and the gate only in disposable fixtures.

The trusted host must independently authenticate the authority issuer and bind
its evidence to the action, root and state identities, exact v1 lock inode,
open descriptors, byte bound and transition ID. Separate trusted checks must
establish local filesystems, exclusive descriptors and outputs, no active or
uncertain consumers, no reachable older launcher that bypasses the coordination
domain, and a safe rollback. A journal, client label, PID, pathname, elapsed
time or agent-provided flag cannot supply these guarantees.

Preparation and rollback hold the existing heavy lock before the capacity
record lock. Existing unresolved runs, capacity and resource records, corrupt
ledgers, or another unfinished transition block the operation. The journal is
created without clobbering and blocks newer Guard reservations until verified
rollback. A partial journal remains a blocker. Rollback closes only this offline
journal; it does not modify launchers or settle transfer charges.

The exact descriptor identities, including descriptor numbers, must still match
for rollback. If process death loses those descriptors, a trusted future
reconciliation design is required; the record must remain blocked. Older
launchers do not read the journal, so proof that they cannot run is an external
activation prerequisite, not a property established by this module.
