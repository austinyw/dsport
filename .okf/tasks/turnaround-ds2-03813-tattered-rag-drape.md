---
type: task
title: 'Turnaround sheet: DS2 03813-03817 tattered rag drape with end supports'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds2/img/objex/bmp/03813.png..03815.png (drape) and 03816.png, 03817.png (supports on either end) (tattered rag drape (03813-03815) with supports on either end (03816+03817)) into art/turnaround_sheets/ds2_03813_tattered_rag_drape.jpg.'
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
  at: 2026-12-14T02:52:00Z
---

# Turnaround sheet: DS2 03813-03817 tattered rag drape with end supports

## Source sprites
- `extract/ds2/img/objex/bmp/03813.png..03815.png (drape) and 03816.png, 03817.png (supports on either end)` (tattered rag drape (03813-03815) with supports on either end (03816+03817))

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec (including the magenta placeholder pixel rule).
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/Gemini_Generated_Image_ussoi6ussoi6usso.jpeg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds2_03813_tattered_rag_drape.jpg`.

## Done when
- `art/turnaround_sheets/ds2_03813_tattered_rag_drape.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

## Result
- Done (2026-12-18): made by the user in ChatGPT (work/chatgpt-batch-34), 1680x945, four views, checked against the sprite.
