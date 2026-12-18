---
type: task
title: 'Turnaround sheet: DS1 00517 fur rug'
description: 'Generate a 16:9 @dark_fantasy_oil turnaround/reference sheet from extract/ds1/img/segobjex/bmp/00517.png (fur rug) into art/turnaround_sheets/ds1_00517_fur_rug.jpg.'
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

# Turnaround sheet: DS1 00517 fur rug

## Source sprites
- `extract/ds1/img/segobjex/bmp/00517.png` (fur rug)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale `00517.png` 8x nearest-neighbor and inspect it.
3. Use `image-generator` (Nano Banana) referencing `00517.png` and `art/turnaround_sheets/Gemini_Generated_Image_ok7f04ok7f04ok7f.jpeg` to produce a 16:9 prop sheet (`Front/Top | 3/4 flat | Side edge | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_00517_fur_rug.jpg`.

## Done when
- `art/turnaround_sheets/ds1_00517_fur_rug.jpg` exists and passes visual inspection against `00517.png` and `@dark_fantasy_oil`.

## Result
- Done (2026-12-17): made by the user in browser Gemini (work/gemini-web/batch-03), 2720x1530, four views, checked against the sprite.
