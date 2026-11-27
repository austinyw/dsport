---
type: task
title: 'Store window (BG2-style shop UI)'
description: 'A store window for the STO stores merchants open: GUISTORE.chu (or a darksun window) and its GUIScript, BG2 layout.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/shops-to-sto.md]
touches: [gemrb/GUIScripts/darksun/, gemrb/override/, tools/storeui.py, tests/scenarios/]
tags: [shops, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T09:30:00Z
sources:
  - id: shops-to-sto
    resource: /tasks/shops-to-sto.md
    title: 'Merchants as STO stores (split off from it)'
---

# Store window (BG2-style shop UI)

## Goal
When a merchant's dialog ends on `StartStore` ([Merchants as STO stores](/tasks/shops-to-sto.md)), a store window opens where the party can buy and sell, laid out like BG2 shops ([idea](/ideas/bg2-style-shops.md)).

Result (2026-11-27): done. `tools/storeui.py` writes `GUISTORE.chu` (one 640x440 window: 6-row stock and backpack lists with scrollbars, cost/value, Buy/Sell/Done, party gold; demo INVSLOTB/BTNHOR/SCRLBAR1) and a placeholder background `storewin.png` into `gemrb/override/`. `darksun/DSStore.py` drives it with the engine's store API and is registered as `GUISTORE` by `Game.py`, because the generic GUISTORE.py shadows darksun copies ([GemRB custom GameType](/engine/gemrb-custom-gametype.md)). Clicking a portrait switches whose backpack is shown. Scenario `store_window` buys the Chatkcha (DI01010) from Jark and sells it back through the window's handlers, with screenshots. Left open as tasks: [item info on right-click](/tasks/store-item-info.md), [Dark Sun look](/tasks/store-window-look.md) (placeholder panel now).

## Context
GemRB's root `GUIScripts/GUISTORE.py` (`OpenStoreWindow`) loads its windows from `GUISTORE.chu`, which the demo data does not have, so today the store opens with no window; `shops-to-sto` buys through the API (`GemRB.ChangeStoreItem`, harness step `buy`). The STOs are plain stores (buy/sell only): no identify, steal, heal, donate, rumours or rooms.

## Approach
Write a `GUISTORE.chu` (BG2 window ids and control layout, darksun art/fonts) into the override, or a darksun `GUISTORE.py` that builds the window in code like the other darksun windows. Only the shopping view is needed: store stock list, party inventory list, prices, party gold, buy/sell/done buttons.

## Done when
A scenario talks to a merchant, the store window shows (screenshot), and buying and selling through its buttons moves the item and the gold; scenarios pass.

## Depends on
- [Merchants as STO stores](/tasks/shops-to-sto.md)
