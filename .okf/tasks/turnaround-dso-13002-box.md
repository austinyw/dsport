---
type: task
title: 'Turnaround sheet: DSO 13002/20105 box (closed and open)'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/dso/img/resource/bmp/20105.png (closed) and extract/dso/img/resource/bmp/13002.png (open) (wooden/storage box, closed (20105) and open (13002) — generate matching closed and open sheets as done for 00168 chest) into art/turnaround_sheets/dso_13002_box_closed.jpg.'
status: draft
task_state: done
priority: 7
size: S
depends_on: []
touches: []
verify_none: 'dev art turnaround sheet in art/turnaround_sheets/, not a game build input'
tags: [art, gemini-only, turnaround, dso]
generated:
  by: antigravity/gemini-4-neon
  at: 2026-12-14T01:53:00Z
---

# Turnaround sheet: DSO 13002/20105 box (closed and open)

## Source sprites
- `extract/dso/img/resource/bmp/20105.png (closed) and extract/dso/img/resource/bmp/13002.png (open)` (wooden/storage box, closed (20105) and open (13002) — generate matching closed and open sheets as done for 00168 chest)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec (including the magenta placeholder pixel rule).
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/ds1_00168_chest_closed.jpg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/dso_13002_box_closed.jpg`.

## Done when
- `art/turnaround_sheets/dso_13002_box_closed.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

## Result
- Done (2026-12-18): made by the user in ChatGPT (work/chatgpt-batch-35), 1664x936, four views, checked against the sprite.
