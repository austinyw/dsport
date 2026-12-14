---
type: task
title: 'Turnaround sheet: DS1 00229 broken yuan-ti statue'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/00229.png (broken statue missing pieces, looks like a yuan-ti) into art/turnaround_sheets/ds1_00229_broken_statue.jpg.'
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
  at: 2026-12-14T00:15:00Z
---

# Turnaround sheet: DS1 00229 broken yuan-ti statue

## Source sprites
- `extract/ds1/img/segobjex/bmp/00229.png` (statue missing some pieces, looks like a yuan-ti)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale `00229.png` 8x nearest-neighbor and inspect it.
3. Use `image-generator` (Nano Banana) referencing the sprite and `art/turnaround_sheets/Gemini_Generated_Image_rwmtmnrwmtmnrwmt.jpeg` to produce a 16:9 4-view prop turnaround (`Front | 3/4 | Side Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_00229_broken_statue.jpg`.

## Done when
- `art/turnaround_sheets/ds1_00229_broken_statue.jpg` exists and passes visual inspection against `00229.png` and `@dark_fantasy_oil`.

## Result
Generated 16:9 4-view `@dark_fantasy_oil` turnaround sheet `art/turnaround_sheets/ds1_00229_broken_statue.jpg` from `extract/ds1/img/segobjex/bmp/00229.png` (56x56, no magenta); verified all 4 views (Front | 3/4 | Side Profile | Back), headless fractured stone neck, four-armed pose (upper raised, lower akimbo), coiled serpent tail, and cracked beveled pedestal.
