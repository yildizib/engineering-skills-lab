# F-001 candidate and v1 compatibility

The normal installer distributes `resource_guard_v1.py`, the unchanged v1
runtime from commit `55657bd66e81181735733943fc7e7e8a4a774d7d`.
`resource_guard.py` is an inactive F-001 candidate, not an installed replacement.
Its standalone `run` command refuses before dispatch because no production
process-tree quiescence verifier exists. Trusted test integrations can inject
verifiers; fixture callbacks are not production evidence.

Original v1 does not understand F-001 transition journals or uncertainty
holds. Staging or removing the inactive candidate does not upgrade v1 or make
its historical behavior safer. Do not activate F-001 concurrently with v1:
a verified launcher transition and a protected, authenticated host evidence
source remain prerequisites. Ambiguous historical records remain unchanged;
only the candidate enforces its evidence-gated holds.

Candidate-era terminal records that contain a child-exit field, including
successful and nonzero exits, need record-specific trusted verification at
each admission. An evidence reference in the record or a sidecar is not
authority by itself. Without an integrated verifier, later candidate operations
and cleanup remain blocked; this does not change the installed v1 runtime.

New candidate scratch records and bundle manifests bind the canonical temporary
root and its device/inode identity. Older candidate scratch records or bundles
without that binding cannot be previewed or cleaned by these paths; retain them
for separately verified recovery. Temp-root selection checks directory access
without a write probe, so a later write can still fail closed (for example,
because of an ACL, quota, or a changed mount).
