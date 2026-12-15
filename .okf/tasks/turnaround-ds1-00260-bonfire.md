---
type: task
title: 'Turnaround sheet: DS1 00260 bonfire'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/00260.png (bonfire) into art/turnaround_sheets/ds1_00260_bonfire.jpg.'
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

# Turnaround sheet: DS1 00260 bonfire

## Source sprites
- `extract/ds1/img/segobjex/bmp/00260.png` (bonfire)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale `00260.png` 8x nearest-neighbor and inspect it.
3. Use `image-generator` (Nano Banana) referencing `00260.png` and `art/turnaround_sheets/ds1_00156_bed.jpg` to produce a 16:9 4-view prop turnaround (`Front | 3/4 | Side Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_00260_bonfire.jpg`.

## Done when
- `art/turnaround_sheets/ds1_00260_bonfire.jpg` exists and passes visual inspection against `00260.png` and `@dark_fantasy_oil`.

## Result
Generated 16:9 4-view `@dark_fantasy_oil` turnaround sheet `art/turnaround_sheets/ds1_00260_bonfire.jpg` from `extract/ds1/img/segobjex/bmp/00260.png` (23x24, no magenta); verified all 4 views of the conical teepee-stacked charred logs, roaring crimson/orange/gold flames, and glowing embers on bare desert earth.
