---
type: task
title: 'Turnaround sheet: DSO 13003/20104 bag (closed and open)'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/dso/img/resource/bmp/20104.png (closed) and extract/dso/img/resource/bmp/13003.png (open) (bag/sack, closed (20104) and open (13003) — generate matching closed and open sheets) into art/turnaround_sheets/dso_13003_bag_closed.jpg.'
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

# Turnaround sheet: DSO 13003/20104 bag (closed and open)

## Source sprites
- `extract/dso/img/resource/bmp/20104.png (closed) and extract/dso/img/resource/bmp/13003.png (open)` (bag/sack, closed (20104) and open (13003) — generate matching closed and open sheets)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec (including the magenta placeholder pixel rule).
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/ds1_00168_chest_closed.jpg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/dso_13003_bag_closed.jpg`.

## Done when
- `art/turnaround_sheets/dso_13003_bag_closed.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

## Result
- Done (2026-12-18, per user): no sheet of its own. Same outline as [dso-13002-box](/tasks/turnaround-dso-13002-box.md) in other colours, so it shares `art/turnaround_sheets/dso_13002_box_closed.jpg`; its 3D model reuses that mesh with its own texture ([sprite3d-recolour-textures](/tasks/sprite3d-recolour-textures.md)).
