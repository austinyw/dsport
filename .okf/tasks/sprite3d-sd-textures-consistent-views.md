---
type: task
title: 'Rendered sprites: make the four SDXL-painted views of a figure agree'
description: 'SDXL paints each view on its own, so the human wears different clothes front, left and right; paint the front first and feed it to the other views (IP-Adapter reference or img2img), so the flanks blend views of one outfit.'
status: draft
task_state: rejected
priority: 8
size: S
parent: sprite3d-sd-textures-run
depends_on: [/tasks/sprite3d-sd-textures-judge.md]
touches: [tools/sprite3d_paint.py, art/style.json]
tags: [art, sprites]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# Rendered sprites: make the four SDXL-painted views of a figure agree

**Rejected (2026-12-15):** the user picked grime 0.5, not the painted look, in [sprite3d-sd-textures-judge](/tasks/sprite3d-sd-textures-judge.md).

## Why
In [sprite3d-sd-textures-run](/tasks/sprite3d-sd-textures-run.md) each view followed its depth hint, but the views disagree: the human is bare-chested with leggings in front and back, wears a tank top over bare legs from the left, and has greaves and a kilt from the right (`work/review/sprite3d-sd-textures/human_views_sdxl.png`). `render_sprites.py --paint` blends views by facing, so on the flanks two different outfits' wear mix. Only worth doing if the user picks the painted look in [sprite3d-sd-textures-judge](/tasks/sprite3d-sd-textures-judge.md).

## Do
- In `sprite3d_paint.py paint`, paint the front view first, then give it to the back, left and right views as an extra IP-Adapter image (or as the img2img start image, at a strength that still lets the depth hint lead), with the same seed.
- Compare `<body>_views_sdxl.png` before and after: does each outfit part (tunic, belt, boots) show in every view? Re-render with `--paint` and redo the review sheets.

## Done when
The four views of each figure show one outfit, and the sheets are back in `work/review/sprite3d-sd-textures/` for the user.
