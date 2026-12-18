---
type: task
title: 'Turnaround sheet: DS2 00628-00630 herbalist stations'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds2/img/objex/bmp/00628.png, 00629.png, 00630.png (herbalist stations (inspect and generate a sheet for each distinct station)) into art/turnaround_sheets/ds2_00628_herbalist_station.jpg.'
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
  at: 2026-12-14T02:46:00Z
---

# Turnaround sheet: DS2 00628-00630 herbalist stations

## Source sprites
- `extract/ds2/img/objex/bmp/00628.png, 00629.png, 00630.png` (herbalist stations (inspect and generate a sheet for each distinct station))

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec (including the magenta placeholder pixel rule).
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/Gemini_Generated_Image_y8ypdsy8ypdsy8yp.jpeg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds2_00628_herbalist_station.jpg`.

## Done when
- `art/turnaround_sheets/ds2_00628_herbalist_station.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

## Result
- Done (2026-12-18): made by the user in browser Gemini (work/gemini-web/batch-19), 2688x1512, four views, checked against the sprite. One sheet per distinct station: 00629 and 00630 are ds2_00629_herbalist_station.jpg and ds2_00630_herbalist_station.jpg, from the same batch.
