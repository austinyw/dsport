---
type: task
title: 'Area scenes: model the pilot areas'' scene parts (D1RG09, D1RG28)'
description: 'Model the ground-art parts the two pilot areas need as reusable Blender assets: for D1RG09 the mauve mesa cliff face and top, the pale rock outcrop clusters and the pink rippled sand; for D1RG28 a modular red brick wall kit (face, lamp, vine crest, corner, end), the brick wall tops, the pink flagstone floor and the olive earth path.'
status: draft
task_state: proposed
parent: area-scene-feature-inventory
priority: 4
size: M
depends_on: []
touches: [tools/blender]
tags: [areas, art, area-scenes]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T23:30:00Z
---

# Area scenes: model the pilot areas' scene parts

**Proposed (agent, 2026-12-18, from [area-scene-feature-inventory](/tasks/area-scene-feature-inventory.md)).**
[area-scene-pipeline](/tasks/area-scene-pipeline.md) places "sprite3d models and scene parts" in each area's
Blender scene, and [area-scene-pilot](/tasks/area-scene-pilot.md) takes D1RG09 and D1RG28 through the route,
but no task builds the scene parts themselves. The inventory ([area scene parts](/reference/area-scene-parts.md),
"The pilots, in words") lists exactly what the two pilots need.

## Why
Without the parts the pipeline has nothing to place but the sprite3d objects. The D1RG09 set is shared by
D1RG0A, D1RG12 and D1RG14 (and F007 outcrops by D1RG0B), so the same assets cover four exterior areas.

## Approach
- D1RG09: F009 mesa cliff face (tileable along a rim curve, height from the DS 64 px south face), M023 mesa top,
  F007 outcrop cluster (3-5 variants), M016 pink rippled sand with pebbles. Colours sampled from the crops in
  `work/area_scene_parts/crops/`.
- D1RG28: F042 as a modular wall kit (straight face, lamp face, crest, outer and inner corner, end cap),
  M065 brick top, M069 pink flagstone with dead-vine decals, M079 olive path.
- Local tools only (Blender, no uploads); assets in the kit file the pipeline reads.

## Done when
Each listed part exists as a Blender asset, a test render of each next to its DS crop is in the task, and the
user has reviewed them.
