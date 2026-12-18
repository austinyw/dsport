---
type: task
title: 'Turnaround sheet: DS1 02240 stone statue base'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/02240.png (base of the stone statue for 02239 / 02246) into art/turnaround_sheets/ds1_02240_snake_statue_base.jpg.'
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

# Turnaround sheet: DS1 02240 stone statue base

## Source sprites
- `extract/ds1/img/segobjex/bmp/02240.png` (base of the stone statue for 02239 / 02246)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/Gemini_Generated_Image_rwmtmnrwmtmnrwmt.jpeg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_02240_snake_statue_base.jpg`.

## Done when
- `art/turnaround_sheets/ds1_02240_snake_statue_base.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

## Result
- Done (2026-12-18): made by the user in browser Gemini (work/gemini-web/batch-16), 2688x1512, four views, checked against the sprite.
