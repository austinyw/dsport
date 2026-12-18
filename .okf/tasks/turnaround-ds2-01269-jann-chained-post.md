---
type: task
title: 'Turnaround sheet: DS2 01269 jann woman chained to post (and empty post)'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds2/img/objex/bmp/01269*.png (jann woman chained to post; last frame is the empty post without the jann (generate matching sheets for chained jann and empty post)) into art/turnaround_sheets/ds2_01269_jann_chained_post.jpg.'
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

# Turnaround sheet: DS2 01269 jann woman chained to post (and empty post)

## Source sprites
- `extract/ds2/img/objex/bmp/01269*.png` (jann woman chained to post; last frame is the empty post without the jann (generate matching sheets for chained jann and empty post))

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec (including the magenta placeholder pixel rule).
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/ds1_00150_human_male.jpg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds2_01269_jann_chained_post.jpg`.

## Done when
- `art/turnaround_sheets/ds2_01269_jann_chained_post.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

## Result
- Done (2026-12-18): made by the user in ChatGPT (work/chatgpt-batch-22), 1672x941, four views, checked against the sprite. ChatGPT gave her long loose auburn hair instead of the purple hood and cloak; accepted by the user.
