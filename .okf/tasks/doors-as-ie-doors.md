---
type: task
title: 'Doors as IE doors'
description: 'Doors are baked into the background, so the arena gates block exits; make them IE doors and translate SET_DOOR/UNBLOCK_CELL.'
status: draft
task_state: done
priority: 1
size: L
depends_on: [/tasks/door-records.md, /tasks/wed-door-tiles.md, /tasks/are-door-entries.md, /tasks/set-door-request.md, /tasks/door-toggle-and-cells.md]
touches: []
tags: [areas, doors]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Doors as IE doors

## Goal
Doors open/close with WED door polygons and search-map changes; scripts unlock them.

## Done when
A scenario opens the arena gate by script and walks through.

## Split (2026-11-26)
Result (2026-11-26): done. Acceptance check met by `arena_opening` (gate opened by the GPL 2 stage, party walks out), plus `door_blocks` and `set_door`. Follow-ups: [Using doors](/tasks/door-use-semantics.md) (actor doors, 102 SET_DOOR TODOs), [other cell blocks](/tasks/block-cells-general.md).

Umbrella: done when its subtasks are. The "arena gate" is the pen gate 2059 (cell 31,21), worked by TOGGLE_STATE + BLOCK/UNBLOCK_CELL, not SET_DOOR; the side gates 2057/2053 are stuck closed on blocked edges. [Using doors](/tasks/door-use-semantics.md) (P2) follows on but is not needed for the acceptance check.

## Depends on
- [Door records](/tasks/door-records.md) → [WED door tiles](/tasks/wed-door-tiles.md) → [ARE door entries](/tasks/are-door-entries.md) → [SET_DOOR](/tasks/set-door-request.md), [Door toggles and cells](/tasks/door-toggle-and-cells.md)
