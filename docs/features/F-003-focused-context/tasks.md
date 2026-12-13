# F-003 — Focused context

[Plan](plan.md) · [Delivery record](delivery-record.md) · [Phase 3](../../tasks.md#phase-3)

| ID | Owner | Criteria | Dependency | Completion evidence | Status |
|---|---|---|---|---|---|
| T0 | Developer | K1–K4 | Existing preparation | Confirm worktree and local data protection | In progress |
| T1 | Architect | K1–K4 | Approved plan | One shared contract and standalone guidance; no ADR or runtime changes needed | Completed |
| T2 | Developer | K1–K3 | T0, T1 | Guides and templates, scoped checks and fixed commit in `engineering-skills-lab-f-003` on `feat/f-003-focused-context` | In progress |
| T3 | PO | K4 | T1 | Frozen full and blind inputs; [checksum and protocol](delivery-record.md#reference-inputs) | Completed |
| T4 | Reviewer | K1–K4 | T2, T3 | Fixed candidate, intact requirements, role boundaries and links | Waiting |
| T5 | Developer | K1–K3 | T4 | Verify artifact, installed copies and project checks on reviewed candidate | Waiting |
| T6 | Tester | K1–K4 | T5 | Fresh complete and stale handoffs; dated pre-CI decision | Waiting |
| T7 | Developer | K4 | T6 | Applicable CI evidence or documented N/A | Waiting |
| T8 | Tester | K1–K4 | T7 | Final criterion results for the same candidate | Waiting |
| T9 | Reviewer | K4 | T8 | Compare focused outcomes with full reference | Waiting |
| T10 | QA | K1–K4 | T9 | Independent comparison and feature-level quality verdict | Waiting |
| T11 | PO | K1–K4 | T10 | Record acceptance decision on the verified version | Waiting |
| T12 | Developer | K1–K4 | T11, authorization | Verify authorized delivery and resource disposition | Waiting |

T0 — Before freeze, project-specific Serena activation could not be verified without possible configuration changes. Use the shared guide's worktree-local search fallback for Markdown; verify local data protection before proceeding.
