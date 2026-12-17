---
type: task
title: 'Turnaround sheet: DS1 00291 thri-kreen'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/00291_0.png, 00291_1.png, and 00291_2.png (thri-kreen) into art/turnaround_sheets/ds1_00291_thrikreen.jpg.'
status: draft
task_state: done
priority: 7
size: S
depends_on: []
touches: []
verify_none: 'dev art turnaround sheet in art/turnaround_sheets/, not a game build input'
tags: [art, gemini-only, turnaround]
generated:
  by: antigravity/gemini-4-neon
  at: 2026-12-14T00:29:00Z
---

# Turnaround sheet: DS1 00291 thri-kreen

## Source sprites
- `extract/ds1/img/segobjex/bmp/00291_0.png`, `00291_1.png`, `00291_2.png` (thri-kreen)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale `00291_0..2.png` 8x nearest-neighbor into a reference strip and inspect it.
3. Use `image-generator` (Nano Banana) referencing the strip and `art/turnaround_sheets/Gemini_Generated_Image_gxhcj7gxhcj7gxhc.jpeg` to produce a 16:9 4-view creature turnaround (`Front | 3/4 | Left Profile | Back`, four arms clearly separated in A-pose, abdomen on the back, generous column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_00291_thrikreen.jpg`.

## Done when
- `art/turnaround_sheets/ds1_00291_thrikreen.jpg` exists and passes visual inspection against `00291_0..2.png` and `@dark_fantasy_oil`.

## Result
- Done (2026-12-17): made by the user in browser Gemini (work/gemini-web/batch-01), 2720x1530, four views, checked against the sprite. The user keeps two versions: `ds1_00291_thrikreen_stocky.jpg` (hands on all four arms, like the sprite) and `ds1_00291_thrikreen_slim.jpg` (thin, long-necked and mantis-like, upper arms raised; the first version's scythe arms did not match its profile view, so the user replaced it with one that has clawed hands on all four arms in every view).
