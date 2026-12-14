---
type: task
title: 'Turnaround sheet: DS1 00516 cabinet (closed and open)'
description: 'Generate matching 16:9 4-view @dark_fantasy_oil turnaround sheets from extract/ds1/img/segobjex/bmp/00516_0.png and 00516_1.png (cabinet, closed and open) into art/turnaround_sheets/ds1_00516_cabinet_closed.jpg and ds1_00516_cabinet_open.jpg.'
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
  at: 2026-12-14T00:47:00Z
---

# Turnaround sheet: DS1 00516 cabinet (closed and open)

## Source sprites
- `extract/ds1/img/segobjex/bmp/00516_0.png` (closed) and `00516_1.png` (open)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale `00516_0.png` and `00516_1.png` 8x nearest-neighbor and inspect both states.
3. Generate `art/turnaround_sheets/ds1_00516_cabinet_closed.jpg` first (referencing `ds1_00168_chest_closed.jpg` / `Gemini_Generated_Image_7vtwpu7vtwpu7vtw.jpeg`), then pass it as a direct reference to generate the matching `art/turnaround_sheets/ds1_00516_cabinet_open.jpg` (as done for `00168` chest).
4. Visually inspect both results.

## Done when
- Both `art/turnaround_sheets/ds1_00516_cabinet_closed.jpg` and `art/turnaround_sheets/ds1_00516_cabinet_open.jpg` exist, match each other consistently, and pass visual inspection against `00516_0..1.png` and `@dark_fantasy_oil`.

## Result
Generated and visually verified matching closed/open 16:9 4-view `@dark_fantasy_oil` turnaround sheets (`art/turnaround_sheets/ds1_00516_cabinet_closed.jpg` and `art/turnaround_sheets/ds1_00516_cabinet_open.jpg`) faithful to `00516_0.png` and `00516_1.png`.
