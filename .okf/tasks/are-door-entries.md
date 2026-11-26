---
type: task
title: 'ARE door entries'
description: 'Write ARE door entries with DS state, impeded cells and script names, so closed doors block and open doors let the party through.'
status: draft
task_state: done
priority: 1
size: M
depends_on: [/tasks/wed-door-tiles.md]
touches: [tools/ie/formats.py, tools/rgn2area.py, tools/doors.py, tests/scenarios/door_blocks.json, tests/baf/doorpos.baf]
tags: [areas, doors]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T00:00:00Z
---

# ARE door entries

## Goal
Result (2026-11-26): done (committed with door-toggle-and-cells, since closing the gate at load broke `arena_opening` until the toggle was translated). 71 ARE doors; stuck → locked, lock 100. `door_blocks` passes: closed gate keeps the party in the pen, `OpenDoor` from the area lets it out. Lessons in [Area conversion](/conversion/area-conversion.md) and [Play-test harness](/testing/play-test-harness.md) (position probes).

Each WED door gets an ARE door: script name `DR<oid>` (originally planned as `DS<oid>`) (so translated scripts can name it), WED door id, flags from the DS state (closed, locked), closed impeded cells = the DS door cells in search-map coordinates, open impeded cells = the hinge, open/closed polygons and use points.

## Context
- Today the area keeps the GMAP as loaded, but DS blocks a closed door's cells when the region loads; so the pen gate 2059 (cell 31,21) is walkable in the port.
- GemRB `Door::UpdateDoor`: the inactive state's impeded cells are cleared, the active state's get DOOR_IMPASSABLE(|DOOR_OPAQUE). The search map itself must leave those cells passable.
- `Area.build` writes 0 doors (ARE offset 0xA4).
- Stuck (0x04) doors: DS won't move them when used; map to locked without a key unless a script opens them (decide in the task and record).

## Done when
A scenario `door_blocks` shows the party cannot walk through the closed pen gate 2059, and passes after `OpenDoor("DR2059")` from the area script.

## Depends on
- [WED door tiles](/tasks/wed-door-tiles.md)
