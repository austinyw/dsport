---
type: task
title: 'WED door tiles'
description: 'Render doors open and closed into primary/secondary TIS tiles and write WED door entries with polygons.'
status: draft
task_state: done
priority: 1
size: M
depends_on: [/tasks/door-records.md]
touches: [tools/rgn2area.py, tools/ie/formats.py, .okf/conversion/area-conversion.md]
tags: [areas, doors]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T00:00:00Z
---

# WED door tiles

## Goal
Result (2026-11-26): done. 71 door groups / 549 door tiles in 9 areas; offline WED+TIS composition shows gate 2059 closed (secondary) and open (primary); all 14 scenarios pass, no WED errors. In-game closed look needs the ARE doors (next task).

Doors are no longer baked into the background: tiles under a door get a primary (open) and secondary (closed) TIS tile, and the WED has one door entry per door (both leaves of a double door in one entry) with its tile cells and open/closed polygons.

## Context
- `write_wed` writes one overlay and no doors; the door offset equals the wall-group offset.
- GemRB: `Door::ToggleTiles` sets `tileIndex` of the door's tilemap entries to the open/closed index; a tile's `anim[1]` is the secondary tile (WEDImporter reads `secondary` from the tilemap entry; 0xFFFF = none).
- Rendering: [Area conversion](/conversion/area-conversion.md); `Region.render_indexed(skip=...)` already leaves objects out.

## Approach
Render the background without door objects, then once with all doors open and once closed; 64-px tiles that differ get a secondary tile. Polygons: the door sprite's bounding box in area pixels (open and closed).

## Done when
Region 2A builds, the area loads with no WED errors in the harness report, and an offline composition of the WED secondary tiles shows the pen gate closed (an in-game closed look needs ARE doors).

## Depends on
- [Door records](/tasks/door-records.md)
