---
type: task
title: 'Turnaround sheet: DS1 02219 green-robed desert mage'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/02219_0.png, 02219_1.png, 02219_2.png (green-robed desert mage) into art/turnaround_sheets/ds1_02219_green_desert_mage.jpg.'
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
  at: 2026-12-14T01:28:00Z
---

# Turnaround sheet: DS1 02219 green-robed desert mage

## Source sprites
- `extract/ds1/img/segobjex/bmp/02219_0.png, 02219_1.png, 02219_2.png` (green-robed desert mage)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/ds1_00150_human_male.jpg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, relaxed A-pose with separated arms and generous column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_02219_green_desert_mage.jpg`.

## Done when
- `art/turnaround_sheets/ds1_02219_green_desert_mage.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

## Result
- Done (2026-12-18, per user): no sheet of its own. Same outline as [ds1-01563-turban-mage](/tasks/turnaround-ds1-01563-turban-mage.md) in other colours, so it shares `art/turnaround_sheets/ds1_01563_turban_mage.jpg`; its 3D model reuses that mesh with its own texture ([sprite3d-recolour-textures](/tasks/sprite3d-recolour-textures.md)).
