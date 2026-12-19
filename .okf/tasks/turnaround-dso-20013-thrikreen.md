---
type: task
title: 'Turnaround sheet: DSO 20013 thri-kreen'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/dso/img/resource/bmp/20013.png (thri-kreen (DSO race pose series 20000-20013; four arms separated in A-pose, abdomen on back)) into art/turnaround_sheets/dso_20013_thrikreen.jpg.'
status: draft
task_state: done
priority: 7
size: S
depends_on: []
touches: []
verify_none: 'dev art turnaround sheet in art/turnaround_sheets/, not a game build input'
tags: [art, gemini-only, turnaround, dso]
generated:
  by: antigravity/gemini-4-neon
  at: 2026-12-14T01:53:00Z
---

# Turnaround sheet: DSO 20013 thri-kreen

## Source sprites
- `extract/dso/img/resource/bmp/20013.png` (thri-kreen (DSO race pose series 20000-20013; four arms separated in A-pose, abdomen on back))

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec (including the magenta placeholder pixel rule).
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/Gemini_Generated_Image_gxhcj7gxhcj7gxhc.jpeg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, relaxed A-pose with separated arms and generous column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/dso_20013_thrikreen.jpg`.

## Done when
- `art/turnaround_sheets/dso_20013_thrikreen.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

## Result
- Done (2026-12-18): made by the user in ChatGPT (work/chatgpt-batch-37), 1664x936, four views, checked against the sprite.
