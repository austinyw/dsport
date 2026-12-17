---
type: task
title: 'Turnaround sheet: DS1 00217/218/220/221 well'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/00217.png, 00218.png, 00220.png, and 00221.png (4-piece well) into art/turnaround_sheets/ds1_00217_well.jpg.'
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

# Turnaround sheet: DS1 00217/218/220/221 well

## Source sprites
- `extract/ds1/img/segobjex/bmp/00217.png`, `00218.png`, `00220.png`, `00221.png` (4 pieces that compose one well)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Inspect `00217.png`, `00218.png`, `00220.png`, `00221.png` (assemble or tile them 8x nearest-neighbor so the full well reads clearly).
3. Use `image-generator` (Nano Banana) referencing the assembled well and `art/turnaround_sheets/ds1_00156_bed.jpg` to produce a 16:9 4-view prop turnaround (`Front | 3/4 | Side Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_00217_well.jpg`.

## Done when
- `art/turnaround_sheets/ds1_00217_well.jpg` exists and passes visual inspection against `00217/218/220/221.png` and `@dark_fantasy_oil`.

## Result
- Done (2026-12-14): assembled the 4-piece well (`00217/218/220/221.png`) and generated/verified 16:9 4-view (`Front | 3/4 | Side | Back`) `@dark_fantasy_oil` prop turnaround at `art/turnaround_sheets/ds1_00217_well.jpg` (circular reddish-grey stone well, curved golden-ochre tripod poles lashed at apex, hanging blue-water bucket, compact desert sand base).
