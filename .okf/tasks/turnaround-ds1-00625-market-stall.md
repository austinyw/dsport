---
type: task
title: 'Turnaround sheet: DS1 00625 market stall'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/00625.png (market stall) into art/turnaround_sheets/ds1_00625_market_stall.jpg.'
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

# Turnaround sheet: DS1 00625 market stall

## Source sprites
- `extract/ds1/img/segobjex/bmp/00625.png` (market stall — distinct from `00626`)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale `00625.png` 6x nearest-neighbor and inspect it.
3. Use `image-generator` (Nano Banana) referencing `00625.png` and `art/turnaround_sheets/Gemini_Generated_Image_7dxkze7dxkze7dxk.jpeg` to produce a 16:9 4-view prop turnaround (`Front | 3/4 | Side Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_00625_market_stall.jpg`.

## Done when
- `art/turnaround_sheets/ds1_00625_market_stall.jpg` exists and passes visual inspection against `00625.png` and `@dark_fantasy_oil`.

## Result
- Done (2026-12-17): made by the user in browser Gemini (work/gemini-web/batch-03), 2720x1530, four views, checked against the sprite.
