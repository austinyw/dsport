---
type: task
title: 'Turnaround sheet: DS1 00274 skeleton laying down'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/00274.png (skeleton laying down) into art/turnaround_sheets/ds1_00274_skeleton.jpg.'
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

# Turnaround sheet: DS1 00274 skeleton laying down

## Source sprites
- `extract/ds1/img/segobjex/bmp/00274.png` (skeleton laying down)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale `00274.png` 8x nearest-neighbor and inspect it.
3. Use `image-generator` (Nano Banana) referencing `00274.png` and `art/turnaround_sheets/ds1_00156_bed.jpg` to produce a 16:9 4-view prop turnaround (`Front | 3/4 | End Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_00274_skeleton.jpg`.

## Done when
- `art/turnaround_sheets/ds1_00274_skeleton.jpg` exists and passes visual inspection against `00274.png` and `@dark_fantasy_oil`.

## Result
- Done (2026-12-15): generated and visually verified 16:9 4-view (`Front/Side | Elevated 3/4 | End Profile | Opposite Side`) `@dark_fantasy_oil` prop turnaround at `art/turnaround_sheets/ds1_00274_skeleton.jpg` matching `00274.png` (curled/collapsed skeleton draped in tattered brown rags with low skull, curled arm, and one bent/one outstretched leg).
