---
type: task
title: 'DS2: one GemRB area per sub-map'
description: 'build_ds2 splits each multi-sub-map DS2 region into one .ARE per sub-map rect: tiles, search and height maps, actors, doors, containers and info points by containment.'
status: draft
task_state: done
verify: [ds2_submap_areas, ds2_new_game, ds2_walk, ds2_door, ds2_allegiance, ds2_area_load_screen]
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
- **From the table (2026-12-10, [DS2 sub-maps](/reference/ds2-sub-maps.md))**: `submaps.table('ds2')` gives 121 sub-maps in 18 regions. One-sub-map regions are D2RG32, D2RG3D and D2RG3F (D2RG34 has 2: `0,0+98,98` and `102,0+30,49`). Decide GPL 38@0x0b03's room (`63,0+63,27`, door variants): kept in both D2RG01 and D2RG36, D2RG36 likelier. Overlapping rects (whole-region views around rooms, corridor strips, a few off-by-one edges) and entry cells outside every rect (D2RG3F: 8 of 9) are listed on that page: choose a rule (largest wins, or the remainder as its own sub-area).

## Done when
The DS2 build writes the sub-areas, a party can be placed in each (a smoke scenario loads every sub-area), and the DS2 suite passes. Scripts still name the old areas until [ds2-submap-teleports](/tasks/ds2-submap-teleports.md): list what breaks.

**Result (2026-12-10):** the DS2 build writes 119 sub-areas (`D2<region><index>`) in 17 regions next to the whole region areas, cropped to each sub-map rect with its objects by containment; `ds2_submap_areas` loads the party into every one (119/119). GPL 38's room is D2RG36's. What breaks once scripts travel there is listed below; follow-up ds2-submap-region-remainder.

## Work log (agent, 2026-12-10)
- `build_ds2.split_submaps` (after translation, before the area sources are dumped) calls `rgn2area.split_submaps` per region: 119 sub-areas in 17 regions (D2RG32's only rect is the whole region, so it stays one area). Details in [Area conversion](/conversion/area-conversion.md), "DS2 sub-map areas".
- **Names**: `D2<region hex><table index>` (`D23605`), not `D2RG36` + index: area names must stay at 6 characters because GemRB appends SR/HT/LM (`rgn2area.area_name`).
- **Crop**: the origin snaps down to 4 cells (192 area px) so tiles, search cells, the 1x minimap and door tile indexes move by whole units; pixels and search cells outside the rect are painted dark / blocked (checked by eye on `D23606.png`: one cave room, black round it).
- **Overlaps**: each actor, door, container and region goes to the smallest rect holding its cell (the most specific room); entrances to every rect holding them. Region polygons are clamped into the sub-area.
- **GPL 38's room** (`63,0+63,27`): D2RG36 only. D2RG36 has the cell doors at 97,14..19 that GPL 38's IF chain moves the border round (`C36610E`, `C366113`, `C366213`); D2RG01 has no door there (`build_ds2.SUBMAP_DROP`, reference page updated).
- **Remainder**: the region areas D2RGxx stay whole (every object, the scripts' and suite's area names), so nothing that works today breaks. Objects in no rect are printed by the build and stay only in the region area: D2RG3F 73, D2RG3D 29, D2RG3C 14, D2RG01 12, D2RG42 1 (Exit0). Follow-up: [ds2-submap-region-remainder](/tasks/ds2-submap-region-remainder.md).
- **Entry**: the walkable cell nearest the rect's centre outside every region. The first smoke run loaded the party onto D23B07's move trigger, whose script `D2RG3B00` opened dialog `S074AD44` and froze the queues; the 32 sub-areas after it then failed to load.
- **Scenario** `ds2_submap_areas`: LeaveAreaLUA into each of the 119 sub-areas, AreaCheck each: PASS 119/119 in 117 s.

**What breaks once scripts move the party into sub-areas** (none of it today, since nothing travels there yet):
- The sub-areas keep the region's area script; its init guard `AreaCheckObject("D2RGxx",Player1)` is false in a sub-area, so a region's init does not run there ([ds2-submap-cross-area-refs](/tasks/ds2-submap-cross-area-refs.md)).
- Every TELEPORT/LeaveAreaLUA, move-trigger and exit handler names D2RGxx coordinates ([ds2-submap-teleports](/tasks/ds2-submap-teleports.md)).
- Objects exist twice (region area and sub-area) and handlers that touch objects in another room act across areas ([ds2-submap-region-remainder](/tasks/ds2-submap-region-remainder.md), ds2-submap-cross-area-refs).
- Minimaps are the cropped region art, not the REQUEST 34 pictures ([ds2-submap-minimaps](/tasks/ds2-submap-minimaps.md)).

## Justification
The user's option 2 (2026-12-07): the per-room camera bounds come from the area size, since GemRB has no scroll clamp.

## Finish

### Finish refusal 1 (2026-12-10)

Reason: gate-failed rerun still failed: ds2:ds2_exit_d2rg01

Resolved (agent, 2026-12-10): main fixed ds2_exit_d2rg01 in suite-fix-dummy-input-keys (clicks Exit0 left of the portrait column); merged main into the branch and re-ran the gate.
