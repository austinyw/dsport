---
type: task
title: 'Turnaround sheet: DS1 00523 wicked bed'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/00523.png (wicked-looking bed) into art/turnaround_sheets/ds1_00523_wicked_bed.jpg.'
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

# Turnaround sheet: DS1 00523 wicked bed

## Source sprites
- `extract/ds1/img/segobjex/bmp/00523.png` (wicked-looking bed)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale `00523.png` 6x nearest-neighbor and inspect it.
3. Use `image-generator` (Nano Banana) referencing `00523.png` and `art/turnaround_sheets/ds1_00156_bed.jpg` to produce a 16:9 4-view prop turnaround (`Front | 3/4 | End Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_00523_wicked_bed.jpg`.

## Done when
- `art/turnaround_sheets/ds1_00523_wicked_bed.jpg` exists and passes visual inspection against `00523.png` and `@dark_fantasy_oil`.

## Result
Generated 16:9 4-view `@dark_fantasy_oil` turnaround sheet `art/turnaround_sheets/ds1_00523_wicked_bed.jpg` from `extract/ds1/img/segobjex/bmp/00523.png` (44x64, no magenta); verified all 4 views (Front | 3/4 | End Profile | Back), curved horned headboard, diamond-eye medallions, orb footboard finials, golden pillows, and crimson blanket.
