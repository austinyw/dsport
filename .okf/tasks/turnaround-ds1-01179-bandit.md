---
type: task
title: 'Turnaround sheet: DS1 01179 thug/bandit (unarmed)'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds1/img/segobjex/bmp/01179_0.png, 01179_1.png, 01179_2.png (thug or bandit (lose the club, unarmed neutral A-pose)) into art/turnaround_sheets/ds1_01179_bandit.jpg.'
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
  at: 2026-12-14T01:12:00Z
---

# Turnaround sheet: DS1 01179 thug/bandit (unarmed)

## Source sprites
- `extract/ds1/img/segobjex/bmp/01179_0.png, 01179_1.png, 01179_2.png` (thug or bandit (lose the club, unarmed neutral A-pose))

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec.
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/ds1_00150_human_male.jpg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, relaxed A-pose with separated arms and generous column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds1_01179_bandit.jpg`.

## Done when
- `art/turnaround_sheets/ds1_01179_bandit.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

## Result
- Done (2026-12-17): made by the user in browser Gemini (work/gemini-web/batch-08), 2688x1512, four views, checked against the sprite.
