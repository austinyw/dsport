---
type: task
title: 'Area scenes: render each area as a modeled isometric 3D scene in Blender'
description: 'Per area, a Blender scene from the iso layout (clean ground, straight walls), with sprite3d models and scene parts at DS object positions, lit BG2-style, rendered to the area background tiles plus a night version.'
status: draft
task_state: open
priority: 5
size: L
depends_on: [/tasks/area-iso-projection.md, /tasks/sprite3d-sheet-model-pipeline.md]
touches: [tools]
tags: [areas, art, needs-quiet]
verify_none: 'art pipeline: proof is the renders and the pilot area loading in game (area-scene-pilot)'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T23:00:00Z
---

# Area scenes: render each area as a modeled isometric 3D scene in Blender

**Opened (user, 2026-12-18).** Area art direction: every DS area becomes a BG2-style pre-rendered isometric 3D background (reference `extract/ie/bg2/areas/AR0017.png`, `AR0046.png`; see [IE area art](/reference/ie-area-art.md), reference only, never shipped). The user chose to assemble a modeled 3D scene per area, and **to change DS's layout to isometric**: non-walkable/search data and script data are re-projected to match. The old area3d approach (Blender scene generated tile by tile from the DS layout) was closed as a dead end ([area3d-from-layout](/tasks/area3d-from-layout.md): D1RG09 right geometry, wrong colours; D1RG28 right colours, wavy walls). Pilot areas: D1RG09 (exterior) and D1RG28 (city).

## Approach
- Ground and walls from the iso layout as clean shapes: wall runs snapped straight, slopes as simple planes, ground surfaces as textured materials (not DS tile pixels).
- Props: sprite3d models placed at DS object positions (projected); ground features from [area-scene-feature-inventory](/tasks/area-scene-feature-inventory.md).
- Lighting rig matching BG2: one sun plus ambient light outdoors, lamp pools indoors; same camera as IE areas (check the IE projection angle against the exports).
- **Same look as the sprites (user, 2026-12-19)**: figures and gear are rendered separately and drawn over the backgrounds, so they must match. Use the sprite renders' lighting and surface settings ([sprite3d-light-shadow](/tasks/sprite3d-light-shadow.md): key from DS1's upper left, fill, rim, ambient occlusion, cast shadows; [sprite3d-seams-noise](/tasks/sprite3d-seams-noise.md): cavity seams, bump and surface noise) from one shared definition both pipelines import, not a copy; props from the sheet batches get the same material settings. Whichever task lands first creates the shared definition. Check with a sprite frame composited over a rendered area: light direction, contrast and shadow darkness the same.
- Output: the area background (WED/TIS or what GemRB needs), night version, light map; a runner script per area, timings recorded.
- Reference: [IE area art](/reference/ie-area-art.md) (AR0017 interior, AR0046 exterior). Needs Blender (and ComfyUI for models), so it is needs-quiet.

## Done when
The runner renders an area from its iso data in one command, and its output loads in the game (pilot: [area-scene-pilot](/tasks/area-scene-pilot.md)).
