---
type: task
title: 'Rendered sprites: SDXL-painted textures for the worn Athas look'
description: 'Paint worn, dusty textures onto the 3D figures with SDXL guided by depth renders from Blender, baked onto the models so every frame and direction stays consistent, without breaking the recolourable clown-colour regions.'
status: draft
task_state: in-progress
priority: 8
size: M
depends_on: [/tasks/art-painted-comfyui-install.md, /tasks/art-style-spec.md]
touches: [tools/blender/render_sprites.py, tools/blender/paint_views.py, tools/sprite3d_paint.py, tools/grime_review.py, art/style.json]
tags: [art, sprites, blender]
verify_none: 'proven by sprite3d_clown (pilot; harness run on this branch''s build) and pixel checks: --paint is off by default, so the game''s figures are unchanged; painted vs clean role (_id) pass differs in 0.28% / 0.00% of pixels, the run-to-run noise'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-08T13:00:00Z
---

# Rendered sprites: SDXL-painted textures for the worn Athas look

**Opened (user, 2026-12-08):** asked for tasks for the image-to-model pipeline and the parts it shares with the painted-area work ([art-painted-comfyui-install](/tasks/art-painted-comfyui-install.md)); the user installs every tool themselves.

## Context
- [sprite3d-grime-pass](/tasks/sprite3d-grime-pass.md) wants the figures worn and grimy; this is one way to do it.
- Never img2img the rendered frames: 1000-2000 frames per creature would flicker and lose the palette ranges. Paint the model's textures once instead.
- Clown colours ([sprite3d-clown-colours](/tasks/sprite3d-clown-colours.md)): recolourable roles render as a luminance gradient into the IE palette ranges. In those roles a texture may only change brightness (dirt, wear, folds), never hue; colour belongs only to fixed regions.

## Do
1. From Blender render depth (and normal) maps of a figure from front, back and sides.
2. In ComfyUI with the [art-style-spec](/tasks/art-style-spec.md) settings: depth ControlNet + IP-Adapter, paint each view; project and bake onto the UVs in Blender (script under `tools/blender/`).
3. Convert recolourable regions to greyscale detail maps; keep colour in fixed regions.
4. Render the stance set and compare clean vs textured at game zoom on a painted area, if one exists, in `work/review/sprite3d-sd-textures/`.

## Done when
Shots exist for the human figure and the thri-kreen, recolouring still works (scenario `tests/scenarios/pilot/sprite3d_clown.json` passes), and a short `needs-user` task asks the user to judge the look.
