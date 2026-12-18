---
type: task
title: 'Turnaround sheet: DS2 03350 pile of ore'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds2/img/objex/bmp/03350.png (also check 03450.png if 03350 is not the ore pile) (ore in pile) into art/turnaround_sheets/ds2_03350_ore_pile.jpg.'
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
  at: 2026-12-14T02:52:00Z
---

# Turnaround sheet: DS2 03350 pile of ore

## Source sprites
- `extract/ds2/img/objex/bmp/03350.png (also check 03450.png if 03350 is not the ore pile)` (ore in pile)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec (including the magenta placeholder pixel rule).
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/Gemini_Generated_Image_xvlwt9xvlwt9xvlw.jpeg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds2_03350_ore_pile.jpg`.

## Done when
- `art/turnaround_sheets/ds2_03350_ore_pile.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

## Result
- Done (2026-12-18): made by the user in ChatGPT (work/chatgpt-batch-33), 1664x936, four views, checked against the sprite.
