---
type: task
title: 'Turnaround sheet: DS2 03347 pile of boards'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds2/img/objex/bmp/03347.png (more boards in pile (distinct from 03345)) into art/turnaround_sheets/ds2_03347_boards_pile.jpg.'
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
  at: 2026-12-14T02:52:00Z
---

# Turnaround sheet: DS2 03347 pile of boards

## Source sprites
- `extract/ds2/img/objex/bmp/03347.png` (more boards in pile (distinct from 03345))

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec (including the magenta placeholder pixel rule).
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/ds1_00156_bed.jpg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds2_03347_boards_pile.jpg`.

## Done when
- `art/turnaround_sheets/ds2_03347_boards_pile.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

## Note
- 2026-12-18: the sprite is 03347, not 03447 (per user; 03447 is a green ship deck or sail). Renamed from turnaround-ds2-03347-boards-pile.

## Result
- Done (2026-12-18): made by the user in ChatGPT (work/chatgpt-batch-37), 1672x941, four views, checked against the sprite.
