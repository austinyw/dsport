---
type: task
title: 'Store window: item info on right-click'
description: 'Right-clicking an item row in the store window shows the item description window, as in BG2 shops.'
status: draft
task_state: done
priority: 5
size: S
depends_on: [/tasks/store-window.md]
touches: [gemrb/GUIScripts/darksun/DSStore.py, gemrb/GUIScripts/darksun/DSEscGuard.py, tests/scenarios/store_window.json]
tags: [shops, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T15:00:00Z
sources:
  - id: store-window
    resource: /tasks/store-window.md
    title: 'Store window (left open there)'
---

# Store window: item info on right-click

## Goal
In the [store window](/tasks/store-window.md), right-clicking a row in either list (merchant's stock or the backpack) opens the item's description, so the player can see what an item does before buying or selling it (BG2 shops do this; [idea](/ideas/bg2-style-shops.md)).

**Result (2026-12-03):** done. `DSStore.InfoBuy`/`InfoSell` (right-click) load GUIINV.chu window 5 and fill it with `InventoryCommon.UpdateItemDisplay` in display-only mode (no use/read buttons; no identify button on stock entries), modal over the store; Done or Esc (`DSStore.CloseInfo`, asked first by the Esc guard) returns to the store with the marks unchanged. `store_window` right-clicks a stock and a backpack row (shot `store_item_info`); 119/119 scenarios pass.

## Context
- `gemrb/GUIScripts/darksun/DSStore.py`: rows are buttons `10-15` (stock) and `20-25` (backpack); `GemRB.GetStoreItem(i)` / `GemRB.GetSlotItem(pc, slot)` give the entry.
- The demo inventory already has an item info window (GUIINV.chu window 5, `ITINFWIN`) that the darksun inventory uses through GemRB's `InventoryCommon.OpenItemInfoWindow(slotItem, pc)` / `DisplayItem`. Prefer reusing it over a new window ([Working rules](/project/working-rules.md): native features first). Check that it works for a store entry (it was written for inventory slots) and that it opens above the store window.
- [GemRB custom GameType](/engine/gemrb-custom-gametype.md): how DSStore is wired in.

## Approach
Bind `OnRightPress` on each row button to open the info window for that row's item; close returns to the store with the selection unchanged.

## Done when
`store_window` (or a new scenario) right-clicks a stock row through a handler call, a screenshot shows the description over the store, and closing it leaves the store usable; all scenarios pass.

## Depends on
- [Store window (BG2-style shop UI)](/tasks/store-window.md)
