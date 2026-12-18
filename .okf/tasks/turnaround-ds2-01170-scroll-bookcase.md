---
type: task
title: 'Turnaround sheet: DS2 01170-01172 scrolls and bookcase'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds2/img/objex/bmp/01170.png, 01171.png, 01172.png (scrolls and bookcase (01170, 01171, 01172)) into art/turnaround_sheets/ds2_01170_scroll_bookcase.jpg.'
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

# Turnaround sheet: DS2 01170-01172 scrolls and bookcase

## Source sprites
- `extract/ds2/img/objex/bmp/01170.png, 01171.png, 01172.png` (scrolls and bookcase (01170, 01171, 01172))

## Approach
1. Read `art/turnaround_sheets/dark_fantasy_oil.md` for the `@dark_fantasy_oil` style spec (including the magenta placeholder pixel rule).
2. Upscale the source sprite(s) nearest-neighbor and inspect them.
3. Use `image-generator` (Nano Banana) referencing the sprite(s) and `art/turnaround_sheets/Gemini_Generated_Image_7vtwpu7vtwpu7vtw.jpeg` to produce a 16:9 4-view turnaround (`Front | 3/4 | Left Profile | Back`, clean column margins, no text/grids).
4. Visually inspect the result and save to `art/turnaround_sheets/ds2_01170_scroll_bookcase.jpg`.

## Done when
- `art/turnaround_sheets/ds2_01170_scroll_bookcase.jpg` exists and passes visual inspection against the source sprite(s) and `@dark_fantasy_oil`.

## Result
- Done (2026-12-18): made by the user in browser Gemini (work/chatgpt-batch-22), 2688x1512, four views, checked against the sprite. The other two bookcases of the task are ds2_01171_bookcase.jpg and ds2_01172_bookcase.jpg, from the same batch.
