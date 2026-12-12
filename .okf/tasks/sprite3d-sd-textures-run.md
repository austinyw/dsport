---
type: task
title: 'Rendered sprites: paint the figure views in ComfyUI and render them'
description: 'With ComfyUI up, paint the human and thri-kreen views from sprite3d-sd-textures with SDXL (depth ControlNet + IP-Adapter), make the detail maps, render the stance set with --paint and make the clean vs painted review sheets.'
status: draft
task_state: proposed
priority: 7
size: S
parent: sprite3d-sd-textures
depends_on: [/tasks/sprite3d-sd-textures.md]
touches: [art/style.json, tools/sprite3d_paint.py]
tags: [art, sprites, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# Rendered sprites: paint the figure views in ComfyUI and render them

## Why
[sprite3d-sd-textures](/tasks/sprite3d-sd-textures.md) built the whole chain (views, hints, detail maps, `render_sprites.py --paint`) and checked it with a stand-in paint, but a worker cannot start ComfyUI (pitfalls.md), so no view was painted by SDXL.

## Do
- Only with ComfyUI already up (`tools/art_style.py --check` passes); if it is down, set needs-user at once.
- For `mpfb` and `thrikreen` (views already in `D:\Downloads\gemrb\dsport\work\paint\<body>\`; remake with `paint_views.py` if missing), run `sprite3d_paint.py paint <dir> --subject "..."` (human: "a desert warrior in a worn cloth tunic, leather belt and boots"; thri-kreen: "a four-armed insect warrior with ochre chitin and leather straps"), then `detail` and `sheet`. Look at the sheet: does each painted view follow the depth hint (the figure's outline), and do the four views agree roughly (SDXL paints each view on its own)? If the outline drifts, raise `controlnet_strength` in `art/style.json` jobs.texture.
- Render the stance set (`render_sprites.py ... --gear none --paint <dir>`) and the review sheets with `tools/grime_review.py` into `work/review/sprite3d-sd-textures/`, as the parent did with the stand-in.

## Done when
Painted sheets for both figures are in `work/review/sprite3d-sd-textures/` and [sprite3d-sd-textures-judge](/tasks/sprite3d-sd-textures-judge.md) is promoted for the user to judge them.
