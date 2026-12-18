---
type: task
title: 'Turnaround sheet: DS1 00372 magical experiment'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/00372_*.png (magical experiment) into art/turnaround_sheets/ds1_00372_magical_experiment.jpg.'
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

# Turnaround sheet: DS1 00372 magical experiment

## Source sprites
- `extract/ds1/img/segobjex/bmp/00372_*.png` (magical experiment)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale `00372_*.png` 8x nearest-neighbor and inspect the animation frames.
3. Use `image-generator` (Nano Banana) referencing `00372_*.png` and `art/turnaround_sheets/ds1_00156_bed.jpg` to produce a 16:9 4-view prop turnaround (`Front | 3/4 | Side Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_00372_magical_experiment.jpg`.

## Done when
- `art/turnaround_sheets/ds1_00372_magical_experiment.jpg` exists and passes visual inspection against `00372_*.png` and `@dark_fantasy_oil`.

## Result
- Done (2026-12-17): made by the user in browser Gemini (work/gemini-web/batch-05), 2688x1512, four views, checked against the sprite.
