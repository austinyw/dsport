---
type: task
title: 'Turnaround sheet: DS1 00649 potions table'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/00649.png (potions table (check first whether it duplicates an earlier potions table like 00397/00398 or Gemini_Generated_Image_y8ypdsy8ypdsy8yp.jpeg; if duplicate, mark rejected/done with note)) into art/turnaround_sheets/ds1_00649_potions_table.jpg.'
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

# Turnaround sheet: DS1 00649 potions table

## Source sprites
- `extract/ds1/img/segobjex/bmp/00649.png` (potions table (check first whether it duplicates an earlier potions table like 00397/00398 or Gemini_Generated_Image_y8ypdsy8ypdsy8yp.jpeg; if duplicate, mark rejected/done with note))

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/Gemini_Generated_Image_y8ypdsy8ypdsy8yp.jpeg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_00649_potions_table.jpg`.

## Done when
- `art/turnaround_sheets/ds1_00649_potions_table.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

**Result (2026-12-14):** Confirmed `00649.png` is distinct from `00397.png`, `00398.png`, and `Gemini_Generated_Image_y8ypdsy8ypdsy8yp.jpeg`; generated 16:9 4-view `@dark_fantasy_oil` turnaround sheet `art/turnaround_sheets/ds1_00649_potions_table.jpg` (turned bulbous legs and 8 squat amber/crimson/emerald potion jars with matching stoppers) and verified visual quality.
