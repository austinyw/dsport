---
type: task
title: 'Rendered sprites: match the camera to DS1''s perspective'
description: 'Check the render camera (orthographic, 45 degrees down, 62 px/m) against the perspective and scale of DS1''s area art and figures, and adjust it so rendered creatures sit naturally in the converted areas.'
status: draft
task_state: open
priority: 5
size: S
depends_on: [/tasks/sprite-3d-pilot.md]
touches: [tools/blender/render_sprites.py]
tags: [art, sprites, blender, camera, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T03:00:00Z
---

# Rendered sprites: match the camera to DS1's perspective

Follow-up of [sprite-3d-pilot](/tasks/sprite-3d-pilot.md); part of [Phase 6: new art](/tasks/phase-6-art.md).

## Goal
Rendered figures look like they stand in the DS1 areas: same view angle as the area art, same scale as doors, walls and the original figures.

## Notes
- The pilot camera: orthographic, 45 degrees below the horizon, looking from the south, 62 px per metre (a 1.8 m figure is about 80 px, the current DS human PC 78 px). The GemRB wiki's IE value is X 45, Y 0, Z 45, i.e. also looking down a diagonal of the world grid; DS1's areas may use a different elevation (a steeper top-down 3/4 view) and a different ground axis.
- Measure from the converted areas: the visible top vs. front faces of walls and doors, the foreshortening of round objects (wells, pillars, the selection circles), and the original figures' proportions (`tools/sprites.py`, 3x upscaled). Compare in game side by side (a scenario that places a rendered figure next to DS figures and walls).
- Light direction: the pilot lights from the upper left; check the area art's shading.

## Done when
The camera elevation, scale and light are set from these measurements (values recorded with how they were measured), and side-by-side shots look consistent to the user.
