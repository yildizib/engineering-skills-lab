# Shared engineering memory

Use the following four areas in Basic Memory's existing local `main` project. If a custom configuration is selected, apply the same layout in that local project. Specify the Basic Memory project name and relevant area path in every search.

| Area | Information to store |
|---|---|
| General | Verified architecture, design, testing, security, DevOps and AI engineering principles independent of language and project |
| Projects | Decisions, technical preferences, model approvals and durable context only for the relevant repo |
| Learning | Concrete mistakes, causes, verified solutions and reusable lessons |
| Research | Comparisons of models, tools, resources and experiments; conditions, data and limitations |

## Session and assignment

During initial planning, PO determines `Projects/<stable-repo-id>/` and records it with the Basic Memory project name in the quality profile. Distinguish different repos with the same name using separate identities; worktrees use the same project identity. Preserve existing project mappings; if necessary, inspect existing notes first and place them in the new layout while preserving links. Model approval applies only to the project and client explicitly covered by the note. Do not treat a pilot decision in a subfolder as a decision for the parent project.

At session start PO searches for relevant decisions for this repo. For the approved model note, read `model-secimi.md` directly in the project folder. The note must explicitly identify the client and repo. Determine the current client from the session environment; the quality profile may retain a previous client's preference. Include the memory project name and project folder in every specialist assignment. The specialist searches that project's notes and relevant General and Learning subareas using task-relevant keywords. When research or technology selection is needed, find relevant previous results in Research. Bring only useful results into context. For example, use `project=main`, `path=General/Testing` and a task-appropriate `query` with `bm_search`. If nothing is found, do not repeatedly run the same query.

## Recording and verification

At the end of work PO first searches the appropriate area for the same subject before recording durable information. In a new or updated note record scope, source (a repo ADR/plan/delivery link or accessible research source), date and verification status. Write project experience to Learning and research findings to Research. If verification supports a general principle, create or update one general note in General. Link to it from relevant project and source notes. Retain measured results with experimental conditions and limitations. Before carrying a project decision to another project, assess its validity for that project.

Temporary task status remains in `tasks.md` and the Beads mapping; evidence stays in repo delivery records. Do not copy secrets or raw session and test dumps into memory. Model preferences require project/client scope and user approval. If Basic Memory is unavailable, continue using the relevant repo records and reconcile durable decisions when access returns.
