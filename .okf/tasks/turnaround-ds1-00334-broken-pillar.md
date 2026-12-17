---
type: task
title: 'Turnaround sheet: DS1 00334 broken pillar piece'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/00334.png (separate broken pillar piece) into art/turnaround_sheets/ds1_00334_broken_pillar.jpg.'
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

# Turnaround sheet: DS1 00334 broken pillar piece

## Source sprites
- `extract/ds1/img/segobjex/bmp/00334.png` (broken pillar piece — separate sheet from `00333`)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale `00334.png` 8x nearest-neighbor and inspect it.
3. Use `image-generator` (Nano Banana) referencing `00334.png` and `art/turnaround_sheets/Gemini_Generated_Image_rwmtmnrwmtmnrwmt.jpeg` to produce a 16:9 4-view prop turnaround (`Front | 3/4 | Side Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_00334_broken_pillar.jpg`.

## Done when
- `art/turnaround_sheets/ds1_00334_broken_pillar.jpg` exists and passes visual inspection against `00334.png` and `@dark_fantasy_oil`.

## Result
- Done (2026-12-17): made by the user in browser Gemini (work/gemini-web/batch-01), 2720x1530, four views, checked against the sprite.
