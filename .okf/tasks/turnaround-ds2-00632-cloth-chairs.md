---
type: task
title: 'Turnaround sheet: DS2 00632/00633 wooden chairs with thin cloth'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds2/img/objex/bmp/00632.png and 00633.png (wooden chairs with thin cloth covering ONLY — NO plush or upholstery, strictly wood + thin fabric) into art/turnaround_sheets/ds2_00632_cloth_chair.jpg.'
status: draft
task_state: done
priority: 7
size: S
depends_on: []
touches: []
verify_none: 'dev art turnaround sheet in art/turnaround_sheets/, not a game build input'
tags: [art, gemini-only, turnaround, ds2]
generated:
  by: antigravity/gemini-4-neon
  at: 2026-12-14T02:46:00Z
---

# Turnaround sheet: DS2 00632/00633 wooden chairs with thin cloth

## Source sprites
- `extract/ds2/img/objex/bmp/00632.png and 00633.png` (wooden chairs with thin cloth covering ONLY — NO plush or upholstery, strictly wood + thin fabric)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec (including the magenta placeholder pixel rule).
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/Gemini_Generated_Image_v4e1z1v4e1z1v4e1.jpeg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds2_00632_cloth_chair.jpg`.

## Done when
- `art/turnaround_sheets/ds2_00632_cloth_chair.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

## Redo (user, 2026-12-18)
The batch 19 sheet had the wrong shape: the sprite is a wide, low, box-shaped armchair with solid board sides and a four-slat back. Redone at the end of the next batch.

## Result
- Done (2026-12-18): made by the user in ChatGPT (work/chatgpt-batch-21), 1664x936, four views, checked against the sprite. Second try (the batch 19 one had the wrong shape).
