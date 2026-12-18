---
type: task
title: 'Turnaround sheet: DS2 00650 female halfling (2)'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds2/img/objex/cbmp/00650_*.png (female halfling (2)) into art/turnaround_sheets/ds2_00650_creature.jpg.'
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

# Turnaround sheet: DS2 00650 female halfling (2)

## Source sprites
- Also check `extract/ds2/img/objex/bmp/00650_*.png` (female halfling (2))
- `extract/ds2/img/objex/cbmp/00650_0.png, 00650_1.png, 00650_2.png (15 frames total in 00650_*.png)`

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec (including the magenta placeholder pixel rule).
2. Upscale representative standing frames (`00650_0.png`, `00650_1.png`, `00650_2.png`, or other clear views from `00650_*.png`) nearest-neighbor into a reference strip and inspect it.
3. Use `image-generator` (Nano Banana) referencing the sprite strip and an existing character/creature sheet in `art/turnaround_sheets/` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, relaxed unarmed A-pose / neutral stance with separated limbs and generous column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds2_00650_creature.jpg`.

## Done when
- `art/turnaround_sheets/ds2_00650_creature.jpg` exists and passes visual inspection against `00650_*.png` and `@dark_fantasy_oil`.

## Result
- Done (2026-12-18, per user): no sheet of its own. Same outline as [ds2-00595-creature](/tasks/turnaround-ds2-00595-creature.md) in other colours, so it shares `art/turnaround_sheets/ds2_00595_creature.jpg`; its 3D model reuses that mesh with its own texture ([sprite3d-recolour-textures](/tasks/sprite3d-recolour-textures.md)).
