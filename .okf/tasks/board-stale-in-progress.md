---
type: task
title: 'Board: mark the seven merged tasks left at in-progress as done'
description: 'Seven tasks were merged into main with task_state: in-progress and no claim held them, so the board showed them as stalled work.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [.okf/tasks/]
verify_none: 'task-file bookkeeping only; no build input, scenario or run tool changes'
tags: [tasks, board]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-07T00:00:00Z
---

# Board: mark the seven merged tasks left at in-progress as done

## Goal
The board's "In progress" section lists only tasks a session actually holds.

## Context
- `session.py status` (2026-12-07): 0 claims, no task worktrees, yet 7 task files on main said `task_state: in-progress`.
- Each had its merge on main (`git log --merges --grep=<slug>`) and a Result/Outcome section, so the work was finished: `session.py start` writes `in-progress` into the worktree's task file (`set_in_progress`), the session committed it and never set `done`, and `finish` merged without checking.
- Tasks: ds1-starting-party-vs-captures (29ff0783), ds2-cbmp-hit-die-frames (fa889c8e), ds2-spell-cast-cap (b9168864), dualclass-drop-guicommon-patch (9e46c164), harness-record-click-vs-talk (e85d31eb), options-menu-display (8be7703c), sprite3d-gear-colours-show (ccc86043).

## Done when
The seven are `done`; the board shows 0 in progress with no claims.

## Result (2026-12-07)
- Set the seven to `done` with `okf_tasks.set_fields`; board regenerated. Root cause filed as [finish-requires-done-state](/tasks/finish-requires-done-state.md).
