# F-002 — draft tasks

[Main work](../../tasks.md#phase-1) · [Plan and criteria](plan.md) · [Handoff](delivery-record.md)

Roles are proposed owners; no specialists have been assigned yet. Task separation is finalized with the Architect's input after T0. All rows are leaf tasks.

| ID | Owner | Prerequisite | Criterion and completion evidence | Status |
|---|---|---|---|---|
| T0 | PO | — | K1–K2, K9: model, Git and preparation record in the profile; user requested mandatory clarification, incorporated into K9 and T4 scope | Completed |
| T0a | Developer | User exception | K3: evidence for six tools and Git hygiene in the [profile](../../quality-profile.md); repo root, Beads CLI available | Completed |
| T1 | Architect | T0 + T0a | K10 scope PASS: migrate authored content; preserve installed identifiers, persisted keys and user changes | Completed |
| T2 | Developer | T1 + relevant Git authorization | K5: [#11](https://github.com/yildizib/engineering-skills-lab/issues/11), `feat/f-002-agent-governance`, repo root, base `0262d1e`. Actions 0 workflows; protection/ruleset 403, PR checks to be verified at T10 | Completed |
| T3 | Developer | T2 | K1–K2, K8: `e8fb000` model guide, editable table, no repeated approval and cost record; installation tests passed | Completed |
| T4 | Developer | T2 + updated T1 | K10: align quality profile and delivery placeholder with English acceptance criteria | In progress |
| T5 | Developer | T2 | K5–K6, K10: inventory complete; gh issue edit and gh issue view confirmed English title and K1–K10 in #11 | Completed |
| T6 | Developer | T3–T5 | K1–K10: corrected candidate, named regression results and changed-line coverage before review | In progress |
| T7 | Reviewer | T6 | K1–K10: `affd2a4` Reviewer FAIL; repeat both assessments on the corrected candidate | Blocked |
| T8 | Developer | T7 | K1–K10: full suite, package checks and upgrade verification on the same candidate | Waiting |
| T9 | Tester | T8 | K1–K10: independently verify both language paths and close K1/K3/K7 evidence gaps before authorizing CI | Waiting |
| T10 | Developer | T9 + authorization | K5–K6: required push, actual PR status via `gh pr create`, `gh pr view` and `gh pr checks`, mandatory CI links or rationale for not applicable | Waiting |
| T11 | Tester | T10 | K1–K10: final report per criterion for the candidate | Waiting |
| T12 | QA | T11 | K1–K10: feature-level assessment | Waiting |
| T13 | PO | T12 | K7–K10: compare user needs to evidence and accept or reopen | Waiting |
| T14 | Developer | T13 + authorization | K5–K6: authorized merge, issue and resource closure results | Waiting |
| T15 | PO | T14 | K1–K9: record closure and handoff to F-001 by reading delivery records without modifying them | Waiting |

T3–T5 are parallel only if their files and deliveries can be separated. Shared files belong to T6. T6 may only receive integration-ready deliveries awaiting combined evidence. If technical environment preparation is needed after T0, the authorized installation owner provides it; the PO does not execute it.

History: 2026-12-12 — T0: model, Git and initial preparation approval obtained. T0a assigned to Terra low for preparation. Architect and product development begin after this evidence.

2026-12-12 — T9 `e853af6` 23:53:04 +03:00: no preliminary approval. Terra low closed the test area. The approved Terra medium level was used because the initial assessment lacked behavioral evidence. T10 closed.

2026-12-12 — T5/T6 `e8fb000`: the user's choice of `gh` CLI for GitHub will be added directly to the Developer role. New candidate awaited before T7.

2026-12-12 — T5/T6/T7 `397989ab789523838178dbcd7167a0dcf2d3f947`: Reviewer FAIL. CI execution remained with the PO in the main flow; an out-of-candidate delivery record and evidence of the installed Developer copy are required. `tests/test_install.py` is in test scope for verification of the packaged governance guide; the Markdown boundary applies only to docs plan inputs.

2026-12-12 — T4 reopened on the same candidate: Architect FAIL, positive handoff path between the two PO profiles and author of preparation evidence missing. T4/T5 → T6 correction assigned to the same Developer, `feat/f-002-agent-governance`, repo root.

2026-12-12 — T4/T5/T6 `e853af6219970ade2ef31e817390ad30c864fa32` delivered. T7 reopened; reasons for rejecting the previous candidate and new installation evidence are in the delivery record.

2026-12-12 — T2 complete. T3 → T4 → T5 → T6 sequential package assigned to the same Developer, `feat/f-002-agent-governance`, repo root. Plan inputs: F-002 K1–K9, profile v2 and linked roadmap, F-001 plan and architecture drafts; relevant Markdown files only, excluding F-001 implementation.
