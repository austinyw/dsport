---
type: task
title: 'Track untranslated GPL sites per game on the board'
description: 'The build lists every GPL statement the translator could not express (todo_rgn*.txt) but nothing counts them over time; record the totals per build and show them on the board.'
status: draft
task_state: open
priority: 2
size: S
depends_on: []
touches: [tools/todo_summary.py, tools/okf_tasks.py, AGENTS.md, .okf/translation/gpl-script-translation.md, .okf/tasks]
tags: [translation, workflow, audit]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T05:50:00Z
---

# Track untranslated GPL sites per game on the board

**Opened (agent, 2026-12-04):** from [audit-2026-12-04](/tasks/audit-2026-12-04.md).

## Context
- 2026-12-04, DS1 main build: `work/ds1/src/todo/todo_rgn*.txt` has 2,764 lines = 1,680 distinct GPL sites; 1,457 without the "move trigger registered always" notes. 417 lines are conditions "assumed true", 991 "body skipped". Biggest groups: assignment not expressible, engine-computed lnum conditions, talk triggers for unplaced objects, computed-object NOORDERS / SET_ALLEGIANCE / disposition / GOXY / CLONE / HUNT, storage TELEPORT.
- This is the nearest thing to a completion measure for the port and no task or report follows it.

## Approach
- **Revised 2026-12-04 (user asked to do it while ds2-main-build-baseline and ds2-ward-door-stairs hold mainbuild.py and bafbuild.py):** the todo lines already carry the site (`<file>@<addr>`) and the reason (after ` -- `), so no build change is needed. `tools/todo_summary.py` reads a game's `work/<game>/src/todo/todo_rgn*.txt` (main's by default) and writes `todo/summary.json`; `okf_tasks.py` runs it on main's output, appends `work/todo-history.csv` when main's built commit changes, and prints totals with the delta on the board. The original plan follows.
- Stage A writes `todo/summary.json` per game: distinct sites total and per reason (numbers in the reason normalised), plus counts of "assumed true" and "body skipped", and if cheap the total GPL statements translated so a percentage exists.
- mainbuild stores it with the baseline and appends a line to `work/todo-history.csv` (date, commit, game, totals). `okf_tasks.py` prints the current totals and the change since the previous build at the top of the board.
- AGENTS.md: a task that touches `tools/translate/` records before/after totals in its result line.
- File one task per top reason group (top 8) that has none yet, each with its site count, so the queue has DS1 translation work ranked by sites removed.

## Done when
The board shows DS1 (and DS2 once main builds it) site totals with a delta, and the top reason groups each have a task with a count.
