---
type: task
title: 'Turnaround sheet: DS1 00648 table with food'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/00648.png (table with food) into art/turnaround_sheets/ds1_00648_food_table.jpg.'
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
  at: 2026-12-14T01:01:00Z
---

# Turnaround sheet: DS1 00648 table with food

## Source sprites
- `extract/ds1/img/segobjex/bmp/00648.png` (table with food)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/Gemini_Generated_Image_y8ypdsy8ypdsy8yp.jpeg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_00648_food_table.jpg`.

## Done when
- `art/turnaround_sheets/ds1_00648_food_table.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

**Result (2026-12-14):** Generated 16:9 4-view `@dark_fantasy_oil` turnaround sheet `art/turnaround_sheets/ds1_00648_food_table.jpg` from `extract/ds1/img/segobjex/bmp/00648.png` (roasted fowl, ham joint, bread loaves, and pewter fruit platter on dark rustic wood table); verified all four views are geometrically consistent and match the style spec.
