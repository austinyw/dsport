---
type: task
title: 'Turnaround sheet: DS2 02609 potted tree'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds2/img/objex/bmp/02609.png (also check 03609.png if 02609 is not the potted tree) (potted tree) into art/turnaround_sheets/ds2_02609_potted_tree.jpg.'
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

# Turnaround sheet: DS2 02609 potted tree

## Source sprites
- `extract/ds2/img/objex/bmp/02609.png (also check 03609.png if 02609 is not the potted tree)` (potted tree)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec (including the magenta placeholder pixel rule).
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/ds1_00156_bed.jpg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds2_02609_potted_tree.jpg`.

## Done when
- `art/turnaround_sheets/ds2_02609_potted_tree.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

## Result
- Done (2026-12-18): made by the user in ChatGPT (work/chatgpt-batch-30), 1664x936, four views, checked against the sprite.
