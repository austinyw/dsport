---
type: task
title: 'DS2 sub-areas: what stays in the whole region areas'
description: 'Decide the region areas D2RGxx once the party travels into sub-areas: drop the objects the sub-areas now hold, and place the objects that stand in no sub-map (D2RG3F 73 actors, D2RG3D 29 doors, D2RG3C 14, D2RG01 12, D2RG42 Exit0).'
status: draft
task_state: proposed
priority: 5
size: M
parent: ds2-submap-area-split
depends_on: [/tasks/ds2-submap-teleports.md]
touches: [tools/build_ds2.py, tools/rgn2area.py]
tags: [ds2, areas, build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS2 sub-areas: what stays in the whole region areas

**Opened (agent, 2026-12-10):** follow-up of [ds2-submap-area-split](/tasks/ds2-submap-area-split.md).

## Do
- `build_ds2.split_submaps` writes the sub-areas next to the region areas, which stay whole (every actor, door, container and region) because every script and suite scenario still names them. Once [ds2-submap-teleports](/tasks/ds2-submap-teleports.md) moves the party into the sub-areas, each object lives twice: remove from the region area what a sub-area holds (or drop the region area where nothing is left).
- Objects in no sub-map rect (the build prints them per region): D2RG3F 73 (its only border is one 20x13 room; 8 of 9 entry cells lie outside it), D2RG3D 29 (doors DR2445..DR2455 and cell doors right of its `0,0+45,98` border), D2RG3C 14 (Psurlons, Rybochka, Jann), D2RG01 12 (Dodger, Axestopper and others in the top strip, entry cells 34,8 and 55,8), D2RG42 one exit (Exit0). Decide per region: a remainder sub-area, the nearest sub-map, or the region area as it is.
- Move the suite scenarios that start in a split region (`"area": "D2RG3E"`, `D2RG38`, `D2RG3D`, ...) to the sub-area that holds their position.

## Done when
No object exists in both a region area and a sub-area, every object stands in some area the party can reach, and the DS2 suite passes.

## Justification
ds2-submap-area-split kept the region areas whole so the suite and scripts keep working before the teleports exist; this is the cleanup that the split leaves.
