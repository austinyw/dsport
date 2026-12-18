---
type: task
title: 'Turnaround sheet: DS1 01899 dead body'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/01899.png (dead body) into art/turnaround_sheets/ds1_01899_dead_body.jpg.'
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

# Turnaround sheet: DS1 01899 dead body

## Source sprites
- `extract/ds1/img/segobjex/bmp/01899.png` (dead body)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/ds1_00156_bed.jpg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_01899_dead_body.jpg`.

## Done when
- `art/turnaround_sheets/ds1_01899_dead_body.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

## Result
- Done (2026-12-18): made by the user in browser Gemini (work/gemini-web/batch-13), 2688x1512, four views, checked against the sprite. Looser than the sprite: the outstretched arm points sideways rather than past the head, the pose shifts between side-lying and flat on the back, and the blood is at the waist; accepted by the user.
