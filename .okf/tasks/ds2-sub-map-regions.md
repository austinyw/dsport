---
type: task
title: 'DS2 sub-map regions: MAP_BORDER and OVERHEAD_MAP (REQUEST 33/34)'
description: 'DS2 scripts limit the view to a part of a region (REQUEST 33) and switch its automap picture (34); find which regions hold several sub-maps and give them their own bounds in GemRB.'
status: draft
task_state: done
priority: 5
size: M
depends_on: []
touches: [tools/translate/actions.py, tools/build_ds2.py]
verify_none: "planning only (user, 2026-12-07: plan the split as several tasks before coding); no code or game change, the five child tasks carry the scenarios"
tags: [ds2, translator, areas]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 sub-map regions

**Opened (agent, 2026-12-03):** from [ds2-request-codes](/tasks/ds2-request-codes.md). REQUEST 33 (`MAP_BORDER`, 92 sites, e.g. D2RG01 GPL 48@0x00b7 `REQUEST(33, gname[7], 26016, 103082)`) clamps the camera to a cell rectangle of the region; REQUEST 34 (`OVERHEAD_MAP`, 39 sites) picks the automap BMP `region*25 + a + 20100` ([DS2 REQUEST codes](/reference/ds2-request-codes.md)). So one DS2 region can hold several maps (floors, buildings) shown one at a time.

## Do
- List the regions and rectangles the scripts set (most are constant; some computed from locals, `lbignum[0] = lnum[6] * 1000 + lnum[7]`), and the BMPs 20100+ that exist.
- Decide per region: split the area into one GemRB area per sub-map (then 33 becomes part of the teleport), or keep one area and accept that the view can scroll past the border (GemRB has no scroll clamp action). If a choice changes how the game looks, ask the user (needs-user).
- Translate 33/34 accordingly; a scenario for one sub-map region.

## Done when
No `MAP_BORDER`/`OVERHEAD_MAP` TODO left in the DS2 build, or each that stays has a recorded reason.

## Inventory (2026-12-06)
- **Sites**: 116 unique `MAP_BORDER` (REQUEST 33) and 50 unique `OVERHEAD_MAP` (REQUEST 34) GPL sites across 16 of the 19 built DS2 regions (9 GPLs compute `MAP_BORDER` dynamically via `lbignum[0]/lbignum[1]`: GPL 4, 21, 30, 38, 74, 119, 244, 268, 313).
- **Overhead map BMPs in `RESOURCE.GFF`**: 96 BMPs (`20104..21952`, formula `region*25 + a + 20100`):
  - Single-area / full-map: `D2RG32` (1 rect `0,0+128,98`, BMP 0), `D2RG34` (1 rect `0,0+98,98`, BMPs 0..1), `D2RG3F` (1 rect `24,59+20,13`, no BMP).
  - Multi-sub-map (2–5 sub-maps): `D2RG33` (3 rects, BMPs 1..3), `D2RG3B` (3 rects, BMP 0), `D2RG3C` (dyn + const, BMPs 1,2,4,5), `D2RG3D` (2 halves, BMPs 0..1), `D2RG3E` (2 halves, BMPs 0..1), `D2RG42` (dyn, BMPs 1..5), `D2RG43` (const + dyn, BMPs 1,3,4), `D2RG44` (2 halves, BMPs 1..2), `D2RG45` (3 rects, no BMP).
  - Large multi-sub-map (9–24 sub-maps): `D2RG01` (BMPs 0..9), `D2RG36` (dyn + const, BMPs 0..8), `D2RG38` (24 constant interior rooms in GPL 81, BMPs 1..24), `D2RG39` (BMPs 0..10), `D2RG3A` (12 constant rects in GPL 96, no BMP), `D2RG41` (dyn, BMPs 0..8). Plus unused/unbuilt `rgn 0x00` (5 BMPs) and `rgn 0x4a` (3 BMPs).

## Answer (user, 2026-12-07)
**Option 2: split the multi-sub-map DS2 regions into separate `.ARE` areas**, with DS2's per-room camera bounds and its sub-map pictures as their maps. This brings the cross-area work listed below (the 9 dynamic `lbignum` scripts, intra-region teleports, triggers and object references across the new areas). Plan it as several atomic tasks (e.g. the area split in the build first, then the script rewrites, then REQUEST 33/34) before coding.

## Plan (agent, 2026-12-10)
What the scripts do, checked in `extract/ds2/gpl/gpl004.gpl`: a sub-map change is always one sequence: `TELEPORT(32766, region, x, y, 0)`, then `REQUEST(34, .., bmp, 0)` (picture), `REQUEST(33, .., origin, size)` (border), `REQUEST(38, .., x, y)` (view), `REQUEST(37, .., 0, 1)` (fade in). The "dynamic" borders are not computed at run time: GPL 4@0x03cd is a `COMPARE(gnum[12])` table that sets `lnum[6..9]` (corners) to constants per case (case 0: cells 1,1..102,97), and 0x0215 turns them into `lbignum[0]/[1]`. So every border can be found at build time, and the TELEPORT target cell decides the sub-map (the rect that contains it). The DS2 build has 4418 `MAP_BORDER`/`OVERHEAD_MAP` TODO lines today (most in `D2RG32.baf` 1716, `D2RG3E` 593, `D2RG4400` 382: the same chunks inlined many times).

Steps, one task each (all `proposed`, `parent: ds2-sub-map-regions`), in order:
1. [ds2-submap-table](/tasks/ds2-submap-table.md): a build-time table of every region's sub-maps (rect, BMP, entry cells), the COMPARE-table borders resolved; checks rects don't overlap.
2. [ds2-submap-area-split](/tasks/ds2-submap-area-split.md): build_ds2 writes one `.ARE` per sub-map (tiles, search/height maps, actors, doors, containers, info points by containment).
3. [ds2-submap-minimaps](/tasks/ds2-submap-minimaps.md): the BMPs 20100+ as each sub-area's map picture; a drawn map for sub-maps without one.
4. [ds2-submap-teleports](/tasks/ds2-submap-teleports.md): TELEPORT to a sub-map becomes travel to its sub-area; REQUEST 33/34 become nothing (the area is the border), 38 rebased; scenario.
5. [ds2-submap-cross-area-refs](/tasks/ds2-submap-cross-area-refs.md): script, trigger and object references that now cross sub-areas (MAS init, creatures acted on from another room).

This task ends with the plan; the code work and its "Done when" move to the five tasks.

**Result (agent, 2026-12-10):** planned as five proposed tasks above (the user promotes them); no code change here.

## Question for the user (answered above)
How should DS2 sub-map regions handle `MAP_BORDER` (33) and `OVERHEAD_MAP` (34)?
1. **Keep one GemRB area per DS2 region (recommended)**: translate 33/34 to no-ops (documented as accepted). All intra-region scripts, object references, party follow, creature teleports, and the 9 dynamic `lbignum` scripts work without cross-area rewrites; unvisited sub-maps stay hidden under GemRB's shroud. Trade-off: the player can scroll past a room border into black void or already-explored rooms on the same 128×98 canvas, and the map window shows the full region instead of DS2's 96 pre-drawn sub-map BMPs.
2. **Split multi-sub-map DS2 regions into separate `.ARE` areas**: authentic per-room camera bounds and minimaps, but splits ~14 regions into ~90+ `.ARE` files (24 in `D2RG38` alone), requires resolving 9 dynamic `lbignum` scripts, and turns intra-region teleports/triggers/object refs into cross-area logic.
3. **Keep one area per region now + file an upstream GemRB camera-clamp task**: keeps one `.ARE` per region and avoids cross-area rewrites while tracking scroll clamping as a future engine feature.
