---
type: task
title: 'Turnaround sheet: DS1 01124 desert woman in robe'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/01124_0.png, 01124_1.png, 01124_2.png (desert woman in robe, weathered/plain, not glamorous/beautiful) into art/turnaround_sheets/ds1_01124_desert_robed_woman.jpg.'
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
  at: 2026-12-14T01:12:00Z
---

# Turnaround sheet: DS1 01124 desert woman in robe

## Source sprites
- `extract/ds1/img/segobjex/bmp/01124_0.png, 01124_1.png, 01124_2.png` (desert woman in robe, weathered/plain, not glamorous/beautiful)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/Gemini_Generated_Image_dhaw8qdhaw8qdhaw.jpeg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, relaxed A-pose with separated arms and generous column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_01124_desert_robed_woman.jpg`.

## Done when
- `art/turnaround_sheets/ds1_01124_desert_robed_woman.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

## Result
- Done (2026-12-17): made by the user in browser Gemini (work/gemini-web/batch-08), 2688x1512, four views, checked against the sprite.
