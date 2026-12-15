---
type: task
title: 'Turnaround sheet: DS1 00239 warrior (unarmed)'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/00239_0.png, 00239_1.png, and 00239_2.png (warrior, without the axe) into art/turnaround_sheets/ds1_00239_warrior.jpg.'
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

# Turnaround sheet: DS1 00239 warrior (unarmed)

## Source sprites
- `extract/ds1/img/segobjex/bmp/00239_0.png`, `00239_1.png`, `00239_2.png` (warrior — **lose the axe**, unarmed neutral A-pose)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale `00239_0..2.png` 8x nearest-neighbor into a reference strip and inspect it.
3. Use `image-generator` (Nano Banana) referencing the strip and `art/turnaround_sheets/ds1_00150_human_male.jpg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, relaxed unarmed A-pose with separated arms, **no axe**, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_00239_warrior.jpg`.

## Done when
- `art/turnaround_sheets/ds1_00239_warrior.jpg` exists and passes visual inspection against `00239_0..2.png` (without the axe) and `@dark_fantasy_oil`.

## Result
- Done (2026-12-14): generated and visually verified 16:9 4-view (`Front | 3/4 | Left Profile | Back`, unarmed A-pose, no axe) `@dark_fantasy_oil` turnaround sheet at `art/turnaround_sheets/ds1_00239_warrior.jpg` matching `00239_0..2.png` (copper-auburn hair, bare-chested criss-cross leather harness, oval-buckled belt, green wristbands, leather loincloth, brown boots).
