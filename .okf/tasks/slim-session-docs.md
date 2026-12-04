---
type: task
title: 'Slim the docs every session reads first'
description: 'AGENTS.md + task-workflow.md + working-rules.md are ~6.4 k tokens, read by nearly every worker session at its start and carried to its end: 13.6% of all carried tool output since 2026-12-02. Split them into a short checklist and reference concepts read on demand.'
status: draft
task_state: open
priority: 4
size: M
depends_on: []
touches: [AGENTS.md, .okf/project/task-workflow.md, .okf/project/working-rules.md, tools/workers.py]
tags: [workflow, process, tokens]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Slim the docs every session reads first

**Opened (agent, 2026-12-03):** from [token-review-2026-12-03](/tasks/token-review-2026-12-03.md). `tools/token_report.py --since 2026-12-02` over 211 worker sessions: 352 reads of AGENTS.md / task-workflow.md / working-rules.md (25.7 k chars together, ~6.4 k tokens), 26.8 M tokens carried = 13.6% of all tool output carried, the largest single kind. They are read at the start, so every later call re-reads them.

## Do
- Keep in AGENTS.md (or one new short concept) only what each session needs: the session loop, the BUILD/BASELINE lines, the commit and testing musts, the never-do rules. Target under 2 k tokens.
- Move the rest to reference sections read when needed: the rebuilder and worktree internals of task-workflow.md ("Parallel sessions", "Unattended workers" are mostly about how tools/session.py and tools/mainbuild.py work), the building details of working-rules.md.
- Point the worker prompt (tools/workers.py rule 2) at the short version.
- Nothing may be lost: each removed line moves to a concept or is already said there.

## Done when
The start-of-session reading is under 2 k tokens, and a `token_report.py` run over the next day's worker logs shows the share of these reads drop.
