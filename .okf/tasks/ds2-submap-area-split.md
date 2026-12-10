---
type: task
title: 'DS2: one GemRB area per sub-map'
description: 'build_ds2 splits each multi-sub-map DS2 region into one .ARE per sub-map rect: tiles, search and height maps, actors, doors, containers and info points by containment.'
status: draft
task_state: proposed
priority: 5
size: L
parent: ds2-sub-map-regions
depends_on: [/tasks/ds2-submap-table.md]
touches: [tools/build_ds2.py, tools/rgn2area.py]
tags: [ds2, areas, build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS2: one GemRB area per sub-map

**Opened (agent, 2026-12-10):** step 2 of the [ds2-sub-map-regions](/tasks/ds2-sub-map-regions.md) plan.

## Do
- For each region with more than one sub-map in [ds2-submap-table](/tasks/ds2-submap-table.md), crop the converted area (`rgn2area.convert(..., write_are=False)` in `build_ds2.extract`) to each rect: tilemap, search/height/light maps, then actors, doors, containers, info points and travel regions by the cell they stand on. Names: `D2RGxx` plus the sub-map index (8 characters at most).
- Single-sub-map regions (D2RG32, D2RG34, D2RG3F) stay one area, cropped to their rect only if that removes black border.
- Exits (MAS move triggers) and the new-game start point go to the sub-area that holds their target cell.
- An object that stands in no rect: report it and keep it in the region's first sub-area.

## Done when
The DS2 build writes the sub-areas, a party can be placed in each (a smoke scenario loads every sub-area), and the DS2 suite passes. Scripts still name the old areas until [ds2-submap-teleports](/tasks/ds2-submap-teleports.md): list what breaks.

## Justification
The user's option 2 (2026-12-07): the per-room camera bounds come from the area size, since GemRB has no scroll clamp.
