---
type: task
title: 'Measure carried tokens of the upstream pages after the checklist'
description: 'After a few days of worker runs, check with token_report.py whether upstream sessions read the short checklist instead of paging through gemrb-upstream-mrs.md, and record the figure.'
status: draft
task_state: proposed
priority: 6
size: S
parent: upstream-mrs-checklist
depends_on: [upstream-mrs-checklist.md]
touches: [.okf/tasks/upstream-mrs-checklist.md]
tags: [process, tokens]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T12:00:00Z
---

# Measure carried tokens of the upstream pages after the checklist

**Opened (agent, 2026-12-06):** from [upstream-mrs-checklist](/tasks/upstream-mrs-checklist.md). Before it, reads of `.okf/reference/gemrb-upstream-mrs.md` carried ~6.3 M tokens (44 calls in ~30 sessions since 2026-12-04, the top file). Since its merge, `session.py start` prints `.okf/reference/gemrb-upstream-checklist.md` as READ FIRST for every `upstream` task.

## Do
- Once at least ~10 upstream sessions have run after the merge: `tools/token_report.py --since <merge date>`.
- Record in the parent task's Outcome: carried tokens and calls for both pages, sessions that read the long page and which sections they still needed.
- If a section is still paged through regularly, move its must into the checklist.

## Done when
The parent task has the before/after figure.
