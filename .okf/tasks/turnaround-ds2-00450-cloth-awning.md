---
type: task
title: 'Turnaround sheet: DS2 00450 cloth awning'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds2/img/objex/bmp/00450.png (cloth awning) into art/turnaround_sheets/ds2_00450_cloth_awning.jpg.'
status: draft
task_state: done
priority: 7
size: S
depends_on: []
touches: []
verify_none: 'dev art turnaround sheet in art/turnaround_sheets/, not a game build input'
tags: [art, gemini-only, turnaround, ds2]
generated:
  by: antigravity/gemini-4-neon
  at: 2026-12-14T02:46:00Z
---

# Turnaround sheet: DS2 00450 cloth awning

## Source sprites
- `extract/ds2/img/objex/bmp/00450.png` (cloth awning)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec (including the magenta placeholder pixel rule).
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/Gemini_Generated_Image_7dxkze7dxkze7dxk.jpeg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds2_00450_cloth_awning.jpg`.

## Done when
- `art/turnaround_sheets/ds2_00450_cloth_awning.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

## Redo (user, 2026-12-18)
The batch 17 sheet was rejected: Gemini painted four poles where the sprite has two. Redone at the end of batch 19.

## Result
- Done (2026-12-18): made by the user in browser Gemini (work/gemini-web/batch-19), 2688x1512, four views, checked against the sprite. Second try (the first had four poles).
