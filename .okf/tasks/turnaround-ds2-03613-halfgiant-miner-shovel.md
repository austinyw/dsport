---
type: task
title: 'Turnaround sheet: DS2 03613 half-giant miner working with shovel'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds2/img/objex/bmp/03613_*.png (half-giant miner working with shovel) into art/turnaround_sheets/ds2_03613_halfgiant_miner_shovel.jpg.'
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
  at: 2026-12-14T02:52:00Z
---

# Turnaround sheet: DS2 03613 half-giant miner working with shovel

## Source sprites
- `extract/ds2/img/objex/bmp/03613_*.png` (half-giant miner working with shovel)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec (including the magenta placeholder pixel rule).
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/ds1_00150_human_male.jpg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, relaxed A-pose / clear pose with separated limbs and generous column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds2_03613_halfgiant_miner_shovel.jpg`.

## Done when
- `art/turnaround_sheets/ds2_03613_halfgiant_miner_shovel.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

## Result
- Done (2026-12-18): made by the user in ChatGPT (work/chatgpt-giants-2), 1672x941, four views, checked against the sprite.
