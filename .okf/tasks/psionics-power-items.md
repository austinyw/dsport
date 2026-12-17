---
type: task
title: 'Psionics: items that teach a power or raise its rank'
description: 'DS1''s power items (RDFF 1400-1499, 91F7:03D0) teach a power at rank 1 or raise a known one a rank; the port has the rank store (DSPsionics.RaiseRank) but no item that uses it.'
status: draft
task_state: done
parent: psionics-power-ranks
priority: 6
size: M
depends_on: [/tasks/psionics-power-ranks.md]
touches: [gemrb/GUIScripts/darksun/DSPsionics.py, gemrb/GUIScripts/darksun/GUIINV.py, tools/items.py]
verify: [psionics_power_items]
tags: [psionics, items, rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# Psionics: items that teach a power or raise its rank

**Opened (agent, 2026-12-12):** follow-up of [psionics-power-ranks](/tasks/psionics-power-ranks.md).

## Why
[DS1 psionics](/gameplay/psionics.md) "Items": `RDFF` 1400-1499 (`91F7:03D0`) teach a power at rank 1, or raise a known one a rank (at most 30), with no class, discipline or count check. psionics-power-ranks added the rank store (GLOBAL `DSPR<slot>_<id>`, `DSPsionics.RaiseRank`) and the level-up raise; no item uses it, so a PC reading such an item in the port gains nothing.

## Do
- Find which DS1 (and DS2) items are power items (1400-1499) and what the port's converted items do on use today.
- On use: a new power `LearnSpell` (DSPsionics readies it), a known one `RaiseRank`; consume the item as DS1 does.

## Done when
A scenario uses a power item twice on one PC: the first teaches the power (rank 1), the second raises it to rank 2 (score +1).

## Result
**Result (agent, 2026-12-12):** DS1 has 11 power items, RDFF 1419-1430 (no 1429; IT1R row 99, special 6, quantity = SPIN id; 1400-1418 are wizard scrolls); DS2 has none. The port converted them to plain MISC items with no header, so Use did nothing. Now `tools/items.py` types them as potions (Use offered) with a self header (opcode 171 `DSPS<id>`, 1 charge) and writes `DSPSITEM.2DA` (ITM -> SPL); `GUIINV.py` patches `InventoryCommon.ConsumeItem` to send a listed item to `DSPsionics.StudyItem` (unknown: `LearnSpell`, rank 1; known: `RaiseRank`), remove one, and show the outcome in the inventory message window. Scenario `psionics_power_items` (two Ego Whip items on a fighter: learned at rank 1, then rank 2, score +1, both used up) passes; docs in psionics.md "Items". At rank 30 the item is still used up (DS1 untraced there).
**Verifier fail 1 fixed (agent, 2026-12-12):** the scenario now opens the inventory (`GUIINV.OpenInventoryWindow()`), loads the item info window (`WIN_ITEMINFO`, then `WIN_ITEMINFO2`), asserts control 9 offers Use and presses it for each item, as scroll_learning.json does; no direct `ConsumeItem` call. `harness.py psionics_power_items`: PASS expects 4/4, 20s.
**Parked (agent, 2026-12-13):** main merged in (psionics.md conflict resolved; this fixed the DS1 gate fail in healer_party_hurt, an older copy of that scenario). Gate: DS1 15/15 passed once, but the DS2 Stage A rebuild and a retry were stopped by work/workers.stop. Still to do: `session.py gate psionics-power-items --build` until "finish precheck passed", then set done.

## Verifier

### Verifier fail 1 (2026-12-12)

Reasons: Change tests/scenarios/psionics_power_items.json so each of the two Uses goes through the inventory the way a player does, following scroll_learning.json. Open the inventory (`GUIINV.OpenInventoryWindow()`), load the item info window (`GemRB.LoadWindow(5, 'GUIINV')` with alias `WIN_ITEMINFO`, then `InventoryCommon.UpdateItemDisplay`), assert that control 9 offers Use, and then do `{"press": ["WIN_ITEMINFO", 9]}`. Do this instead of calling `InventoryCommon.ConsumeItem(...)` directly. Keep the existing rank, score, message-window and item-used-up expects after each press, then rerun `--gate` and `--prove`.

- check-done-when: pass - I ran `harness.py psionics_power_items` and got "PASS expects 4/4, 13s, end: steps done"; its py steps confirm rank 1 then rank 2 with score +1, and both DI01420 items are used up.
- check-scenarios: fail - psionics_power_items.json gets to the change by calling `InventoryCommon.ConsumeItem(GemRB.GetSlotItem(1, slot), 1)` directly from py steps instead of pressing Use (`{"press": ["WIN_ITEMINFO", 9]}`) as scroll_learning.json does; my probe build/verify_ppi_press.json shows that press works.
- check-loosened: pass - `git diff main...HEAD --name-status` shows only the new file tests/scenarios/psionics_power_items.json under tests/, so no existing expect, wait or timeout changed.
- check-todo-delta: n/a - the branch changes tools/items.py, DSPsionics.py and GUIINV.py, none of them a tools/ds1_*/ds2_* translator or a script patch.
- check-followups: pass - the branch adds no new file under .okf/tasks/ and only edits psionics-power-items.md itself.
