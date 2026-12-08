---
type: task
title: 'Board: name the actual scenario files in tasks that touch bare tests/scenarios'
description: '52 ready tasks list the whole tests/scenarios folder in touches, so one held scenario file blocks all of them; name the files instead.'
status: draft
task_state: done
verify_none: 'task-file touches only; no build input, scenario or run tool changes'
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

## Result (Claude, 2026-12-07)
- The idle-workers problem was already solved by [touches-scenario-dir-new-file](/tasks/touches-scenario-dir-new-file.md) (done 2026-12-06): a bare `tests/scenarios` now means "adds a new scenario file" and overlaps nothing (task-workflow, `touches`). What was left is the reverse risk: a task that edits an existing scenario while listing only the folder never clashes.
- 47 non-done tasks had a bare entry. 15 mention an existing scenario in their body; read each:
  - Named the files (they edit them): ds1-default-party-new-game-pick (`start_menu.json`, `pregen_party.json`), ds1-thrikreen-pc-natural-attacks (`ds1_default_party.json`), options-menu-ds-panel (`options_display.json`, bare kept: may add a panel scenario), spell-area-hits-caster (`spell_area_fireball.json`), library-runner-travel-and-steps (`ds2_death_clone_loot.json`, `ds2_death_give.json`, `ds2_pc_death.json`, bare kept for the other ports).
  - Kept bare, with reason: harness-start-pos-null-probe and harness-start-probe-silent-skip fix whichever scenarios a full run exposes, so the files cannot be named before the run (the session should add them to `touches` once known).
  - Kept bare, only run or cite a scenario (bare = their new scenario): creature-spell-area-score, creature-spell-range-stepback, ds2-ending-sequence, ds2-exit-walk-in, journal-raiders-truce, plus the 32 that name no existing scenario.
- Counts (empty-board `okf_tasks.plan`, 155 ready): plan width 31 before and after, as expected since bare entries no longer clash; the change only makes the five tasks above clash with others editing the same file. `okf_tasks.py --check`: ok.
