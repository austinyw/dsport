---
type: task
title: 'Turnaround sheet: DS1 00223 stone golem'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/00223_0.png through 00223_8.png (stone golem) into art/turnaround_sheets/ds1_00223_stone_golem.jpg.'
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
  at: 2026-12-14T00:15:00Z
---

# Turnaround sheet: DS1 00223 stone golem

## Source sprites
- `extract/ds1/img/segobjex/bmp/00223_0.png` through `00223_8.png` (stone golem)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale representative frames of `00223_0..8.png` 8x nearest-neighbor into a reference strip and inspect it.
3. Use `image-generator` (Nano Banana) referencing the sprite strip and `art/turnaround_sheets/ds1_00150_human_male.jpg` to produce a 16:9 4-view creature turnaround (`Front | 3/4 | Left Profile | Back`, neutral A-pose with separated arms and generous column margins so wide shoulders do not clip, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_00223_stone_golem.jpg`.

## Done when
- `art/turnaround_sheets/ds1_00223_stone_golem.jpg` exists and passes visual inspection against `00223_0..8.png` and `@dark_fantasy_oil`.

## Result
- Done (2026-12-14): generated and visually verified 16:9 4-view (`Front | 3/4 | Left Profile | Back`, A-pose) `@dark_fantasy_oil` turnaround sheet at `art/turnaround_sheets/ds1_00223_stone_golem.jpg` matching `00223_0..8.png` (weathered blue-grey granite stone golem with deep hollowed eye sockets, dark slate-teal waist/loin band, and moss-green wrist cuffs).
