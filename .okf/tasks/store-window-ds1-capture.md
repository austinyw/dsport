---
type: task
title: 'Store window: compare with a capture of DS1''s SELL screen'
description: 'Get a screenshot of the running DS1 inventory/SELL screen (DOSBox) and compare it with the store_window shot: the ragged band colour, the slot and grid look, the text colours.'
status: draft
task_state: needs-user
priority: 6
size: S
depends_on: [/tasks/store-window-ds-slots.md]
touches: [tools/storeui.py]
tags: [shops, ui, art, needs-capture]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
sources:
  - id: store-window-ds-slots
    resource: /tasks/store-window-ds-slots.md
    title: 'Store window: DS item slots, scrollbar and a reference capture'
---

# Store window: compare with a capture of DS1's SELL screen

## Goal
The store window is dressed in DS1 art ([Dark Sun look](/tasks/store-window-look.md), [DS slots and scrollbar](/tasks/store-window-ds-slots.md)), but nobody has seen the original's trading screen running. An unattended worker cannot drive DOSBox to a merchant, so this needs a capture from the user.

## Open questions (for the user)
- Please take a DOSBox screenshot (Ctrl+F5) of DS1 trading with a merchant (e.g. Jark in the first city: talk, "Show me what you have"), showing the inventory/SELL screen (WIND 13500) with items in the grid, and put it in `ref/captures/ds1-sell.png` (main checkout) or attach the path in this file.
- If convenient, a second shot with an item selected (to see how DS marks a selected slot).

## Then compare (agent)
- BMP 13001's outer ragged band: dark red (PAL 1000 index 16) as we draw it, or another colour in the game (a different palette at runtime)?
- The slot look (BMP 13007 cells of the BMP 13008 grid) and how a selected item shows; our DSSLOT frame 1 uses an orange rim.
- Text colours of the SELL title and the item names; the MORE paging (we scroll with DSSCRL instead; DS1 has no scrollbar).
- Write the differences into [GemRB custom GameType](/engine/gemrb-custom-gametype.md) and fix the ones worth fixing in `tools/storeui.py`.

## Done when
The capture sits next to the `store_window` scenario's `store_open` shot, the differences are written down, and all scenarios pass.

## Depends on
- [Store window: DS item slots, scrollbar and a reference capture](/tasks/store-window-ds-slots.md)
