---
type: task
title: 'Turnaround sheet: DS1 00241-00245 bone wall (and check 248-250, 252, 254)'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet for the DS1 bone wall (00241-00245.png; also inspect 00248-00250, 00252, 00254.png to see if they belong to it) into art/turnaround_sheets/ds1_00241_bone_wall.jpg.'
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
  at: 2026-12-14T00:29:00Z
---

# Turnaround sheet: DS1 00241-00245 bone wall

## Source sprites
- `extract/ds1/img/segobjex/bmp/00241.png` through `00245.png` (bone wall)
- Also inspect `00248.png`, `00249.png`, `00250.png`, `00252.png`, `00254.png` — check whether they are more pieces/variants of the same bone wall (file follow-up tasks if any are distinct props).

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Tile and upscale `00241..00245` and `00248..00254` 8x nearest-neighbor to inspect how the pieces fit together.
3. Use `image-generator` (Nano Banana) referencing the bone wall sprites and `art/turnaround_sheets/ds1_00156_bed.jpg` to produce a 16:9 4-view prop turnaround (`Front | 3/4 | Side Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_00241_bone_wall.jpg`.

## Done when
- `art/turnaround_sheets/ds1_00241_bone_wall.jpg` exists and passes visual inspection against the bone wall sprites and `@dark_fantasy_oil`, and `00248..00254` are accounted for.

## Result
- Done (2026-12-14): inspected `00241..00245` and `00248, 00249, 00250, 00252, 00254` (confirmed all 10 are modular horizontal/vertical/corner segments of the same giant femur-and-rib bone palisade wall; no distinct props needing follow-up tasks), and generated/verified 16:9 4-view (`Front | 3/4 | Side Profile | Back`) `@dark_fantasy_oil` prop turnaround at `art/turnaround_sheets/ds1_00241_bone_wall.jpg`.
