---
type: task
title: 'Find out why workers never open the READ FIRST GemRB page'
description: 'In 40 worker runs the GemRB bundle page was listed 10 times and opened 0 times: check whether it was wrong or just skipped.'
status: draft
task_state: proposed
parent: read-first-usage-check
priority: 3
size: S
touches: [tools/kb.py, tools/workers.py]
tags: [workflow, docs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T22:00:00Z
---

# Find out why workers never open the READ FIRST GemRB page

**Opened (agent, 2026-12-04):** from [read-first-usage-check](/tasks/read-first-usage-check.md).

## Context
`tools/read_first_usage.py --since '2026-12-04 12:30' --runs`: GemRB page lines 10, opened before or after the first
edit 0. Most came from the `GemRB side:` fallback (e.g. `data/ie-file-formats.md` for combat-bmp-hit-die-frames),
which is broad.

## Approach
- For the 10 runs, judge whether the page fit the task and whether the run read GemRB source instead
  (`tools/doc_usage.py --runs`).
- Then drop the fallback, point it at a section line, or reword the worker prompt line.

## Done when
- The cause is written next to the READ FIRST bullet in task-workflow.md and any change is committed with samples.
