---
type: task
title: 'Turnaround sheet: DS2 03461 woman sitting, knees pulled up'
description: 'Generate a 16:9 4-view @dark_fantasy_oil turnaround sheet from extract/ds2/img/objex/bmp/03461_*.png (woman sitting with her knees pulled up to her) into art/turnaround_sheets/ds2_03461_woman_sitting.jpg.'
status: draft
task_state: open
priority: 7
size: S
depends_on: []
touches: []
verify_none: 'dev art turnaround sheet in art/turnaround_sheets/, not a game build input'
tags: [art, gemini-only, turnaround, ds2]
---

# Turnaround sheet: DS2 03461 woman sitting, knees pulled up

## Source sprites
- `extract/ds2/img/objex/bmp/03461_*.png` (woman sitting with her knees pulled up to her; four near-identical frames)

**Opened (Claude, 2026-12-18):** the user pointed out this sprite had no sheet task.

## Approach
Made in ChatGPT with the other turnaround batches (work/gemini-web/tools/make_chatgpt.py).

## Done when
- `art/turnaround_sheets/ds2_03461_woman_sitting.jpg` exists and passes visual inspection against the source sprite and `@dark_fantasy_oil`.
