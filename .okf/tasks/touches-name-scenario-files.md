---
type: task
title: 'Board: name the actual scenario files in tasks that touch bare tests/scenarios'
description: '52 ready tasks list the whole tests/scenarios folder in touches, so one held scenario file blocks all of them; name the files instead.'
status: draft
task_state: open
priority: 2
size: M
depends_on: []
touches: [.okf/tasks]
tags: [workflow]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# Board: name the actual scenario files in tasks that touch bare tests/scenarios

**Opened (user, 2026-12-06):** workers went idle with 100 ready tasks and none free.

## Goal
Every task's `touches` names the scenario files it adds or edits, never the bare `tests/scenarios` folder, so `session.py start` only holds back tasks that really share a file.

## Context
On 2026-12-06 14:34 a worker logged `idle: no free ready task` with 13 claims held and 100 ready tasks. All 100 were skipped for overlap; none for harness or `needs-quiet`. `clash()` in `tools/session.py` (and the copy in `okf_tasks.plan`) treats a folder as containing every file in it. 52 ready tasks list `tests/scenarios` (44) or `tests/scenarios/` (8), so any held task touching one scenario file (5 held did) blocks all 52. Most of them only add a new scenario.

What-if on that board: with bare `tests/scenarios` not clashing, 10 tasks were free at once (0 as is), and the greedy plan from an empty board ran 16 in parallel (8 as is).

## Steps
- List the tasks (any state but done/rejected) whose `touches` has bare `tests/scenarios` or `tests/scenarios/`.
- For each, read the body: replace the folder with the scenario file(s) it will add (a planned name such as `tests/scenarios/ds2_foo.json (new)`) or edit (the existing file). When it cannot be told, keep the folder and say why in the result.
- Run `okf_tasks.py --check` and regenerate the board; rerun the free/plan count above and record before/after.

## Done when
No open task lists bare `tests/scenarios` without a stated reason, and the before/after free-task and plan-width counts are in the result.

See also [touches-scenario-dir-new-file](/tasks/touches-scenario-dir-new-file.md), which stops a bare folder entry clashing at all.
