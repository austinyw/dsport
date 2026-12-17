---
type: task
title: 'Turnaround sheet: DS1 00263/00265 stone arch'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/00263.png and 00265.png (stone arch) into art/turnaround_sheets/ds1_00263_stone_arch.jpg.'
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

# Turnaround sheet: DS1 00263/00265 stone arch

## Source sprites
- `extract/ds1/img/segobjex/bmp/00263.png` and `00265.png` (together form one stone arch)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale and inspect `00263.png` + `00265.png` assembled.
3. Use `image-generator` (Nano Banana) referencing the arch sprites and `art/turnaround_sheets/Gemini_Generated_Image_bdmyhzbdmyhzbdmy.jpeg` to produce a 16:9 4-view prop turnaround (`Front | 3/4 | Side Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_00263_stone_arch.jpg`.

## Done when
- `art/turnaround_sheets/ds1_00263_stone_arch.jpg` exists and passes visual inspection against `00263/00265.png` and `@dark_fantasy_oil`.

## Result
- Done (2026-12-15): assembled `00263.png` (top) + `00265.png` (bottom) and generated/verified 16:9 4-view (`Front | 3/4 | Side Profile | Back`) `@dark_fantasy_oil` prop turnaround at `art/turnaround_sheets/ds1_00263_stone_arch.jpg` (freestanding pointed golden-ochre sandstone block arch with fallen stone blocks and dusty grey rubble base).
