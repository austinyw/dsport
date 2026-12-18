---
type: task
title: 'Turnaround sheet: DS2 00849 creature 00849'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds2/img/objex/cbmp/00849_*.png (creature 00849) into art/turnaround_sheets/ds2_00849_creature.jpg.'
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
  at: 2026-12-14T02:07:00Z
---

# Turnaround sheet: DS2 00849 creature 00849

## Source sprites
- `extract/ds2/img/objex/cbmp/00849_0.png, 00849_1.png, 00849_2.png (6 frames total in 00849_*.png)`

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec (including the magenta placeholder pixel rule).
2. Upscale representative standing frames (`00849_0.png`, `00849_1.png`, `00849_2.png`, or other clear views from `00849_*.png`) nearest-neighbor into a reference strip and inspect it.
3. Use `image-generator` (Nano Banana) referencing the sprite strip and an existing character/creature sheet in `art/turnaround_sheets/` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, relaxed unarmed A-pose / neutral stance with separated limbs and generous column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds2_00849_creature.jpg`.

## Done when
- `art/turnaround_sheets/ds2_00849_creature.jpg` exists and passes visual inspection against `00849_*.png` and `@dark_fantasy_oil`.

## Result
- Done (2026-12-18): made by the user in browser Gemini (work/gemini-web/batch-13), 2688x1512, four views, checked against the sprite. The DS2 psurlon is the same creature as ds1_01907_psurlon (worm head with a lamprey mouth, shaggy grey body, long thin arms): same sheet.
