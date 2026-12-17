---
type: task
title: 'Turnaround sheet: DS1 00493 older human hermit'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/00493_0.png, 00493_1.png, and 00493_2.png (older human hermit) into art/turnaround_sheets/ds1_00493_human_hermit.jpg.'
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

# Turnaround sheet: DS1 00493 older human hermit

## Source sprites
- `extract/ds1/img/segobjex/bmp/00493_0.png`, `00493_1.png`, `00493_2.png` (older human hermit)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale `00493_0..2.png` 8x nearest-neighbor into a reference strip and inspect it.
3. Use `image-generator` (Nano Banana) referencing the strip and `art/turnaround_sheets/ds1_00150_human_male.jpg` to produce a 16:9 4-view character turnaround (`Front | 3/4 | Left Profile | Back`, relaxed A-pose with separated arms and clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_00493_human_hermit.jpg`.

## Done when
- `art/turnaround_sheets/ds1_00493_human_hermit.jpg` exists and passes visual inspection against `00493_0..2.png` and `@dark_fantasy_oil`.

## Result
- Done (2026-12-17): made by the user in browser Gemini (work/gemini-web/batch-03), 2720x1530, four views, checked against the sprite.
