---
type: task
title: 'Task gate: keep a task unclaimable until N worker runs have finished'
description: 'Add an optional frontmatter gate (e.g. wait_runs: 50, wait_since: <timestamp>) that okf_tasks.bucket() treats as blocked until summary.log holds N DONE lines after the timestamp; then put doc-usage-after back to open with it.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tools/okf_tasks.py, .okf/tasks/doc-usage-after.md, .okf/project/task-workflow.md]
tags: [workflow, tooling]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T10:00:00Z
---

# Task gate: keep a task unclaimable until N worker runs have finished

**Opened:** follow-up of [doc-usage-after](/tasks/doc-usage-after.md), which workers claimed twice before any measurement was possible (each early claim is a wasted run, ~$0.40). It is parked as `later` until this gate exists.

## Approach
- In `tools/okf_tasks.py` `bucket()`, read optional `wait_runs` / `wait_since` fields; count `DONE` lines in `work/worker-logs/summary.log` (main checkout, via `paths`) dated after `wait_since`; fewer than `wait_runs` → `blocked`. A missing log counts as 0.
- Show the count on the board (e.g. `blocked (12/50 runs)`) so the user sees progress.
- Document the two fields in the `task_state` table area of `.okf/project/task-workflow.md`.
- Set doc-usage-after to `task_state: open` with `wait_runs: 50`, `wait_since: '2026-12-04 01:37:32'`; regenerate the board and check it shows as blocked.

## Result
2026-12-04: `okf_tasks.py` reads `wait_runs` / `wait_since`; `bucket()` returns `blocked` until enough `DONE` lines postdate `wait_since`, and the board shows `waits for N/M worker runs since …`. doc-usage-after is `open` with the gate (1/50 at merge); with `wait_runs: 1` it buckets as `ready`. Fields documented in task-workflow.md "Task fields".

## Done when
`okf_tasks.py` keeps doc-usage-after out of `ready()` until 50 runs postdate the merge, and doc-usage-after is `open` again.
