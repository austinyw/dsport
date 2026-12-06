---
type: task
title: 'session.py: a bare tests/scenarios touch means "adds a new scenario" and does not clash'
description: 'clash() treats a bare tests/scenarios entry as every scenario file, blocking dozens of tasks; read it as "adds a new file" instead.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tools/session.py, tools/okf_tasks.py, .okf/project/task-workflow.md]
tags: [workflow]
verify_none: workflow tool change (tools/session.py, tools/okf_tasks.py), verified by clash() assertions and before/after board counts
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# session.py: a bare tests/scenarios touch means "adds a new scenario"

**Opened (user, 2026-12-06):** workers went idle with 100 ready tasks and none free.

## Goal
In `clash()` (`tools/session.py`) and the matching `clash` in `okf_tasks.plan`, a bare `tests/scenarios` or `tests/scenarios/` entry means "adds a new scenario file" and overlaps nothing. A task that edits an existing scenario must name that file.

## Context
On 2026-12-06 all 100 ready tasks were blocked by overlap, 52 of them only because they list the bare folder and 5 held tasks touched one scenario file each. With this rule, 10 were free at once (0 before) and the empty-board plan width went from 8 to 16. See [touches-name-scenario-files](/tasks/touches-name-scenario-files.md) for the data and the board-side fix.

## Steps
- Change both `clash` functions (or make `okf_tasks.plan` reuse session's) so the bare scenario folder never clashes; keep a named file clashing with the same file.
- Write the rule into `.okf/project/task-workflow.md` where `touches` is described: name an existing scenario you edit; the bare folder only for new ones.
- Rerun the free/plan counts on the current board and record them.

## Done when
A held task touching `tests/scenarios/x.json` no longer blocks a task touching bare `tests/scenarios`, still blocks one touching `tests/scenarios/x.json`, the workflow note says so, and the counts are in the result.

## Result (agent, 2026-12-06)
**Done:** added `NEW_FILE_DIRS = {'tests/scenarios'}` and `touches_clash()` in `tools/okf_tasks.py` (reused by both `okf_tasks.plan` and `session.clash`) so bare `tests/scenarios` / `tests/scenarios/` entries never clash, while specific files (`tests/scenarios/x.json`), subfolders (`tests/scenarios/pilot`), parent directories (`tests`), and globs (`tests/scenarios/*.json`) still clash as before. Documented the rule in `.okf/project/task-workflow.md`.
- Board counts (114 ready tasks, current claims): free tasks **7 → 21** (gemini **3 → 17**, claude **7 → 21**); empty-board `okf_tasks.plan` width **13 → 20**.
