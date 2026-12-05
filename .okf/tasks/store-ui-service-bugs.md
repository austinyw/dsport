---
type: task
title: 'DSStore: fix free drinks, backpack ItemInfo Identify button, tab reset and Unselect'
description: 'Fix four UI/logic bugs in DSStore.py from store-service-screens, item-identification, and tavern-drinks-rumors.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSStore.py, tests/scenarios/tavern_drinks.json, tests/scenarios/item_identify.json]
tags: [store, gui, bug, audit]
verify: [tavern_drinks, item_identify, store_window, store_services]
generated:
  by: antigravity/gemini
  at: 2026-12-03T23:01:00Z
---

# DSStore: fix free drinks, backpack ItemInfo Identify button, tab reset and Unselect

## Goal
**Result (2026-12-05):** bugs 1-3 fixed in DSStore.py with scenario checks; 4 was not a bug (GemRB clears identify marks through the sell unmark), documented in gemrb-facts. DS1 suite 135/135; DS2 17/18, the one failure ds2_journal_end also fails on main ([ds2-journal-end-trace-mismatch](/tasks/ds2-journal-end-trace-mismatch.md); one of its two runs here failed the temple-quest expect instead of the trace).
Fix four concrete bugs in `gemrb/GUIScripts/darksun/DSStore.py` introduced across `store-service-screens` (`84ccbcb`, `3ffdaf5`), `item-identification` (`c040194`), and `tavern-drinks-rumors` (`846bc37`):
1. **Free drinks disabled** (`DSStore.py:554`, `RedrawDrinks`): `ok = price and price <= GemRB.GameGetPartyGold()` disables `BTN_BUY` whenever a drink costs `0` gold. Check `0 <= S["drink"] < count and price <= GemRB.GameGetPartyGold()` instead.
2. **Identify button left active in display-only backpack `ItemInfo`** (`DSStore.py:370-399`): right-clicking an unidentified backpack item (`stock=False`, active in both Buy/Sell and Identify views) calls `InventoryCommon.UpdateItemDisplay(win, slot, 2)` and only disables control `8` (Identify) inside `if stock:`. Because `DSStore` never opens `InventoryCommon`'s window state and never refreshes on it, disable control `8` for both `stock=True` and `stock=False`.
3. **Re-clicking the active Drinks tab clears rumours** (`DSStore.py:176`, `ShowService`): `S["drink"], S["rumours"] = -1, []` runs unconditionally even when `action == S["view"]`. Only reset them when actually switching views (or opening a new store).
4. **Identify mark cleanup in `Unselect`** (`DSStore.py:602-604`): `SelectIdentify` (line 495) marks items with `SHOP_ID | SHOP_SELECT`, while `Unselect` clears PC slots with `SHOP_SELL | SHOP_SELECT`. Verify whether GemRB clears `SHOP_SELECT` on an unidentified item the store does not buy (or in an identify-only store) when switching tabs, switching PCs, or closing the store; if not, unmark with `SHOP_ID | SHOP_SELECT` when `SHOP_ID` is set.

## Context
- Filed from [review-claude-work-gemini](/tasks/review-claude-work-gemini.md).

## Approach
Fix each item in `gemrb/GUIScripts/darksun/DSStore.py` and verify with `store_window`, `store_services`, `item_identify`, and `tavern_drinks`.

## Done when
- All four issues are fixed in `DSStore.py` and covered by scenario checks.

## Depends on
- None

## Outcome
- 1: `RedrawDrinks` enables Drink for any picked drink the party can pay, a free one included (`tavern_drinks`: test tavern DSTFREE with a 0 gold drink, served with 0 gold; the harness `sto` key now takes `drinks` and `rumours`).
- 2: `ItemInfo` blanks and locks the info window's Identify button for backpack items too (`item_identify`: right-click on the unidentified axe shows no Identify).
- 3: `ShowService` does nothing but restate the tab buttons when the shown service is clicked again; `SetupServices` passes `fresh` so a newly opened store still starts clean (`tavern_drinks`: re-click keeps the wine picked and the rumour shown).
- 4: no bug. GemRB 0.9.5 `IsValidStoreItem` reports SHOP_SELECT on any selected item whatever the store accepts, and `ChangeSelectedStoreItem` handles Sell and ID in one branch that toggles the slot's selected flag, so `Unselect`'s SHOP_SELL|SHOP_SELECT clears identify marks. Documented in `Unselect`; `item_identify`'s DSTIDT buys no item types, so its tab-switch and Done checks already cover a mark on an item the store does not buy.
