# Resource management architecture

Today `scripts/install.py` distributes the versioned Guard. Operations running through `scripts/resource_guard.py` coordinate under the same user and Guard root. Direct client calls do not automatically participate in this lock.

Proposed flow: client permissions and adapter → shared evaluation → Guard recheck and reservation for permitted execution → result verification → resource record. Quality evidence remains separate; a resource record is not role approval.

| Decision | Status |
|---|---|
| [ADR-0001 — Central decision and controlled execution](adr/0001-central-decision.md) | Proposed |
