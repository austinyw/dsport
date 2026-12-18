---
type: task
title: 'Turnaround sheet: DS1 00381 giant scorpion (plus ground-burst reference)'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/00381_0.png, 00381_1.png, and 00381_2.png (giant scorpion; also inspect 00381_16..18 bursting out of the ground) into art/turnaround_sheets/ds1_00381_giant_scorpion.jpg.'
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
  at: 2026-12-14T00:47:00Z
---

# Turnaround sheet: DS1 00381 giant scorpion

## Source sprites
- `extract/ds1/img/segobjex/bmp/00381_0.png`, `00381_1.png`, `00381_2.png` (giant scorpion standing poses)
- `extract/ds1/img/segobjex/bmp/00381_16.png`, `00381_17.png`, `00381_18.png` (bursting out of the ground — note for extra detail/pose reference; generate a separate ground-burst turnaround sheet `ds1_00381_giant_scorpion_burst.jpg` if helpful or file a follow-up)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale `00381_0..2.png` and `00381_16..18.png` 6x nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprites and `art/turnaround_sheets/ds1_00182_giant_spider.jpg` to produce a 16:9 4-view creature turnaround (`Front | 3/4 | Left Profile | Back`, clean separation of pincers, legs, and arched stinger tail, generous column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_00381_giant_scorpion.jpg`.

## Done when
- `art/turnaround_sheets/ds1_00381_giant_scorpion.jpg` exists and passes visual inspection against `00381_0..2.png` and `@dark_fantasy_oil`.

## Result
- Done (2026-12-17): made by the user in browser Gemini (work/gemini-web/batch-05), 2688x1512, four views, checked against the sprite.
