---
type: task
title: 'Turnaround sheet: DS2 00719 female merchant'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds2/img/objex/bmp/00719*.png (female merchant) into art/turnaround_sheets/ds2_00719_female_merchant.jpg.'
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

# Turnaround sheet: DS2 00719 female merchant

## Source sprites
- `extract/ds2/img/objex/bmp/00719*.png` (female merchant)

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec (including the magenta placeholder pixel rule).
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/ds1_00150_human_male.jpg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, relaxed A-pose with separated arms and generous column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds2_00719_female_merchant.jpg`.

## Done when
- `art/turnaround_sheets/ds2_00719_female_merchant.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

## Result
- Done (2026-12-18): made by the user in ChatGPT (work/gemini-web/batch-20), 1672x941, four views, checked against the sprite. ChatGPT gave her dark braided hair where the sprite shows a shaved head; kept on purpose (user, 2026-12-18): image models give bald women male faces, which is what the first try did.
