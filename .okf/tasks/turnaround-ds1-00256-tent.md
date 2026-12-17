---
type: task
title: 'Turnaround sheet: DS1 00256/00257 tent'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/00256.png and 00257.png (single tent) into art/turnaround_sheets/ds1_00256_tent.jpg.'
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

# Turnaround sheet: DS1 00256/00257 tent

## Source sprites
- `extract/ds1/img/segobjex/bmp/00256.png` and `00257.png` (together form one tent)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale and inspect `00256.png` + `00257.png` side by side / assembled.
3. Use `image-generator` (Nano Banana) referencing the tent sprites and `art/turnaround_sheets/Gemini_Generated_Image_riqqgpriqqgpriqq.jpeg` to produce a 16:9 4-view prop turnaround (`Front | 3/4 | Side Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_00256_tent.jpg`.

## Done when
- `art/turnaround_sheets/ds1_00256_tent.jpg` exists and passes visual inspection against `00256/00257.png` and `@dark_fantasy_oil`.

## Result
- Done (2026-12-14): assembled `00257.png` (left) + `00256.png` (right) and generated/verified 16:9 4-view (`Front | 3/4 | Side Profile | Back`) `@dark_fantasy_oil` prop turnaround at `art/turnaround_sheets/ds1_00256_tent.jpg` (scavenged patchwork crimson/green/mauve-hide/burnt-sienna/woven-ochre A-frame desert tent with curved bone entrance pole and stone/bone stakes).
