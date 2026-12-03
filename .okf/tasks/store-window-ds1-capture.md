---
type: task
title: 'Store window: compare with a capture of DS1''s SELL screen'
description: 'Get a screenshot of the running DS1 inventory/SELL screen (DOSBox) and compare it with the store_window shot: the ragged band colour, the slot and grid look, the text colours.'
status: draft
task_state: done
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

## The user's captures (2026-12-02)
Four DOSBox shots, from **DS2**, not DS1 ("the shop interfaces are basically the same, and maybe the GemRB default is better"), in `D:\Downloads\gemrb\dsport\ref\captures\` (main checkout, `ref/` is gitignored):
- `Capture.PNG`: the shop. It is the inventory screen with the merchant's portrait top right and, under it, six shop items in a 2x3 grid, each with its price in yellow below (`24`, `1200`, `8`, `400`, `600`, `16000` with the ceramic-piece sign), then the MORE and SELL buttons. Party money (`5,000`) bottom centre.
- `Capture1.PNG`: an item picked up (GRAPPLING HOOK in the name bar at the bottom) and held over the SELL button; a click there sells it. While an item is carried, the backpack grid is outlined in yellow.
- `Capture2.PNG`: the "take it or leave it" dialogue that comes up after clicking SELL.
- `Capture3.PNG`: an item bought, by taking it from the shop grid into the inventory: the money at the bottom is lower and the shop items are in another order, because one is gone.

The user is open to keeping GemRB's default store window where it is better: write the differences down and fix only what is worth it; put a real choice to the user as its own `needs-user` task.

## BG2 references (user, 2026-12-02)
Five more shots in the same folder: `bg2shop.PNG` (the shop screen), `bg2drinks.PNG`, `bg2tavern.PNG`, `bg2temple.PNG`, `bg2identify.PNG`. The user: BG2 "has the superior interfaces. Ours should be a mix of the two", usable like BG2 with Dark Sun's look and font. For this task: compare our store window with both the DS2 shots and `bg2shop.PNG`; keep BG2's handling, take the look from DS. The other four screens are their own tasks ([BG2-style shops](/ideas/bg2-style-shops.md)).

## Then compare (agent)
- BMP 13001's outer ragged band: dark red (PAL 1000 index 16) as we draw it, or another colour in the game (a different palette at runtime)?
- The slot look (BMP 13007 cells of the BMP 13008 grid) and how a selected item shows; our DSSLOT frame 1 uses an orange rim.
- Text colours of the SELL title and the item names; the MORE paging (we scroll with DSSCRL instead; DS1 has no scrollbar).
- Write the differences into [GemRB custom GameType](/engine/gemrb-custom-gametype.md) and fix the ones worth fixing in `tools/storeui.py`.

## Done when
The capture sits next to the `store_window` scenario's `store_open` shot, the differences are written down, and all scenarios pass.

## Depends on
- [Store window: DS item slots, scrollbar and a reference capture](/tasks/store-window-ds-slots.md)

## Outcome (2026-12-03)
Compared `store_open` (copied to `ref/captures/store_open-2026-12-03.png`, main checkout) with the DS2 shots and `bg2shop.PNG`; the differences are written in [GemRB custom GameType](/engine/gemrb-custom-gametype.md). Fixed in `tools/storeui.py`: the selected slot's rim and the Cost/Value/Party gold labels use DS2's gold (251,211,69) instead of orange (DS2 outlines the grid in that gold while an item is carried and prints prices and money in it). Kept from BG2: the two named lists, Buy/Sell/Done, the scrollbar instead of MORE. The ragged band colour cannot be settled from DS2 shots: [follow-up](/tasks/store-window-ds1-band.md). 126/126 scenarios pass.
