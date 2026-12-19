---
type: task
title: 'Area scenes: inventory the features in DS ground art that need modeling'
description: 'For every DS1/DS2 area, list the features painted into the background tiles (buildings, walls, rock formations, trees, water, ruins) and group them into reusable scene parts, to size the modeling beyond the sprite3d sheets.'
status: draft
task_state: done
priority: 5
size: M
depends_on: []
touches: [.okf/reference, tools/area_scene_parts.py, tools/area_scene_parts_names.json]
tags: [areas, art]
verify_none: 'inventory only: a reference page and a data file, no build input'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T23:00:00Z
---

# Area scenes: inventory the features in DS ground art that need modeling

**Opened (user, 2026-12-18).** Area art direction: every DS area becomes a BG2-style pre-rendered isometric 3D background (reference `extract/ie/bg2/areas/AR0017.png`, `AR0046.png`; see [IE area art](/reference/ie-area-art.md), reference only, never shipped). The user chose to assemble a modeled 3D scene per area, and **to change DS's layout to isometric**: non-walkable/search data and script data are re-projected to match. The old area3d approach (Blender scene generated tile by tile from the DS layout) was closed as a dead end ([area3d-from-layout](/tasks/area3d-from-layout.md): D1RG09 right geometry, wrong colours; D1RG28 right colours, wavy walls). Pilot areas: D1RG09 (exterior) and D1RG28 (city).

## Context
DS backgrounds are tile art: buildings, rocks and trees are painted into the tiles, not separate objects. The 363 sprite3d sheets (see [sprite3d-sheet-model-pipeline](/tasks/sprite3d-sheet-model-pipeline.md)) cover objects and figures only. A modeled scene also needs these ground features.

## Approach
- Per area: the tile sets used, and from them the distinct features (cluster repeated tile groups; tile ids are shared across areas, so one feature recurs).
- Group into reusable parts (e.g. "mud-brick wall", "sandstone mesa edge", "palm", "obsidian outcrop"), with the areas each appears in and a sample crop.
- Output: `.okf/reference/area-scene-parts.md` plus a data file in `work/` (part -> areas, sample crops), ranked by how many areas use each part.

## Done when
Every area of DS1 and DS2 is covered, parts are ranked by use, and the pilots' (D1RG09, D1RG28) parts are listed in full.

## Result
**Done (agent, 2026-12-18).** `tools/area_scene_parts.py` matches tiles across regions by image, splits fill (ground materials) from feature cells, and finds parts as Louvain communities of the feature-tile adjacency graph over all 51 regions: **115 feature parts and 122 ground materials**, named by eye (`tools/area_scene_parts_names.json`), ranked by areas, with every one of the 173 area yamls covered (167 rows; 6 whole-region DS2 areas are fully split into sub-maps). [Area scene parts](/reference/area-scene-parts.md) has the ranked tables, the pilots in full (D1RG09: mesa cliff F009, outcrops F007, pink sand M016, mesa top M023, shared with D1RG0A/12/14; D1RG28: brick wall F042, brick tops M065, pink flagstone M069, olive path M079, used nowhere else) and every area's parts; crops, contact sheets and `parts.json` are in `work/area_scene_parts/`. Players notice nothing: inventory only. Follow-up: [area-scene-pilot-parts-kit](/tasks/area-scene-pilot-parts-kit.md) (proposed).
