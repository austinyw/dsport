---
type: task
title: 'Turnaround sheet: DS1 01766 sewer grate (closed and open)'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/01766_0.png and 01766_1.png (sewer grate, closed and open (generate matching closed and open sheets as done for 00168 chest)) into art/turnaround_sheets/ds1_01766_sewer_grate_closed.jpg.'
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
  at: 2026-12-14T01:28:00Z
---

# Turnaround sheet: DS1 01766 sewer grate (closed and open)

## Source sprites
- `extract/ds1/img/segobjex/bmp/01766_0.png and 01766_1.png` (sewer grate, closed and open (generate matching closed and open sheets as done for 00168 chest))

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/ds1_00168_chest_closed.jpg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_01766_sewer_grate_closed.jpg`.

## Done when
- `art/turnaround_sheets/ds1_01766_sewer_grate_closed.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

## Result
- Done (2026-12-17): made by the user in browser Gemini (work/gemini-web/batch-12), 2688x1512, four views, checked against the sprite. The matching open sheet (grate swung up over the dark water) is ds1_01766_sewer_grate_open.jpg, from the same batch.
