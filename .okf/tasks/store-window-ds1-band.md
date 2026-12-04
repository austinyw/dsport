---
type: task
title: 'Store window: confirm the ragged band colour with a DS1 capture'
description: 'The DS2 captures cannot settle whether BMP 13001''s outer ragged band is dark red in the running DS1; one DS1 inventory/SELL screenshot would.'
status: draft
task_state: done
priority: 8
size: S
depends_on: [/tasks/store-window-ds1-capture.md]
touches: [tools/storeui.py]
tags: [shops, ui, art, needs-capture]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T15:00:00Z
sources:
  - id: store-window-ds1-capture
    resource: /tasks/store-window-ds1-capture.md
    title: 'Store window: compare with a capture of DS1''s SELL screen'
---

# Store window: confirm the ragged band colour with a DS1 capture

## Goal
`tools/storeui.py` draws BMP 13001 with its outermost ragged band dark red (PAL 1000 index 16). The user's captures are from DS2, whose inventory screen is another BMP (grey-blue stone), so they cannot confirm DS1's band ([GemRB custom GameType](/engine/gemrb-custom-gametype.md), store notes).

**Result (2026-12-04):** confirmed, no change. DS1 sell screen capture `dsun_025.png` (live palette): the outermost 2 px ring is mostly index 16 = (65, 0, 0), dark red, and 149 of its 150 on-screen indexes equal RESOURCE PAL 1000. `storeui.py`'s dark red band (PAL 1000 index 16) matches. Details: [DS1 screen captures](/reference/ds1-captures.md).

## Open questions (for the user)
- Please take one DOSBox screenshot (Ctrl+F5) of **DS1** (not DS2) on its inventory screen, ideally while trading (WIND 13500, "SELL"), and put it in `ref/captures/ds1-sell.png` (main checkout). Low priority: skip if the red rim in `ref/captures/store_open-2026-12-03.png` looks fine to you.

## Then (agent)
Sample the outer band in the capture; if it is not dark red, change the palette index or colour in `storeui.art` and re-shoot `store_window`.

## Done when
The band colour matches the capture (or the user accepts the current one) and all scenarios pass.
