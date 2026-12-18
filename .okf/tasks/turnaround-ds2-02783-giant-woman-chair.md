---
type: task
title: 'Turnaround sheet: DS2 02783 giant woman in giant chair (and chair alone _8)'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds2/img/objex/bmp/02783_*.png (chair alone at 02783_8.png) (giant woman in giant chair, plus a separate sheet for the empty giant chair by itself (02783_8)) into art/turnaround_sheets/ds2_02783_giant_chair.jpg.'
status: draft
task_state: done
priority: 7
size: S
depends_on: [turnaround-giants-chatgpt-2.md]
touches: []
verify_none: 'dev art turnaround sheet in art/turnaround_sheets/, not a game build input'
tags: [art, gemini-only, turnaround, ds2]
generated:
  by: antigravity/gemini-4-neon
  at: 2026-12-14T02:46:00Z
---

# Turnaround sheet: DS2 02783 giant woman in giant chair (and chair alone _8)

## Source sprites
- `extract/ds2/img/objex/bmp/02783_*.png (chair alone at 02783_8.png)` (giant woman in giant chair, plus a separate sheet for the empty giant chair by itself (02783_8))

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec (including the magenta placeholder pixel rule).
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/Gemini_Generated_Image_v4e1z1v4e1z1v4e1.jpeg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds2_02783_giant_chair.jpg`.

## Done when
- `art/turnaround_sheets/ds2_02783_giant_chair.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

## Result
- Done (2026-12-18): made by the user in ChatGPT (work/chatgpt-giants-2), 1672x941, four views, checked against the sprite. The empty chair is ds2_02783_giant_chair_empty.jpg, from the same set.
