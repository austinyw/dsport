---
type: task
title: 'Item info window on the paper pop-up'
description: 'Dress GemRB item info window (GUIINV window 5, InventoryCommon.UpdateItemDisplay) in the paper pop-up art DSPAPI / DSPAP pieces, as DS2 item pop-up (capture 019), in both games.'
status: draft
task_state: done
verify: [item_info_paper, ds2_item_info_paper]
parent: note-window-paper-frame
priority: 6
size: M
touches: [gemrb/GUIScripts/darksun, tools/dialogui.py, tests/scenarios]
tags: [ui, art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

**Opened (agent, 2026-12-12):** follow-up of [note-window-paper-frame](/tasks/note-window-paper-frame.md).

## Goal
DS2 shows an item's name and buttons on a small paper pop-up (capture 019, BMP 15000 = DSPAPI, 111x87 at 3x). GemRB shows the item info in the demo pack's GUIINV window 5 (name, icon, description text area, right button: Read / Use / Talk; DSNote already turns it into Read for notes).

## Do
- Wrap `InventoryCommon.UpdateItemDisplay` (as DSNote does; chain with it) to set the window's background to a paper sheet built from the DSPAP pieces (`dialogui.assemble`) at the window's size, written in Stage A for both games.
- Text colours that read on paper (DS2 ink 113,12,0, as DSNote.INK); keep the description scrollable.
- Scenario in each game with a shot of an item's info window.

## Justification
The user likes the paper frame for notes and the item pop-up (2026-12-04); the info window is the port's item pop-up.

## Result
**Result (agent, 2026-12-12):** done. `dialogui.frames` writes `DSITEMI` (513x481 paper from the DSPAP pieces, both games); `DSItemInfo.py` (DSUIMix module before DSNote, both wrap `InventoryCommon.UpdateItemDisplay`) sets it as the item info window's background, colours title, name and description in DS2's ink (113,12,0) and moves name, description and scroll bar inside the paper's 36 px rims (description still scrolls). Scenarios `item_info_paper` (DS1, El's Ring) and `ds2_item_info_paper` (DS2, DI03212) pass with a shot each. Kept GemRB's layout and buttons, not DS2's small DSPAPI pop-up: the description needs the room.
**Verifier fail 1 fixed (agent, 2026-12-12):** both scenarios now open the window as a player does: `GUIINV.OpenInventoryWindow()`, then a real right click (`"right": true` press) on the item's backpack slot button (control 30: `GemRB.GetSlotType(slot, pc)["ID"]` for the 1-based slot `GetSlots` returns, as `InventoryCommon.UpdateSlot` maps it; asserted before the click). That runs the slot's `OnRightPress` -> `OpenItemInfoWindow` -> `DisplayItem` -> the DSItemInfo wrapper; the checks (size, text frame, scroll bar x, name) run on the window that click opened (`GemRB.GetView('GUIINV', 5)`, given the alias `WIN_ITEMINFO` only so the real Done press can target it), then the shot and Done. No `LoadWindow` / `UpdateItemDisplay` call is left in either scenario. Both pass (`harness.py item_info_paper`; `harness.py ds2_item_info_paper --ds2`, exit 0, shot: the flask's info window on the paper, ink text, Done inside the rims).

## Verifier

### Verifier fail 1 (2026-12-12)

Reasons: Both scenarios (`item_info_paper`, `ds2_item_info_paper`) must open the item info window the way a player does: open the inventory and right-click the item's slot (a harness click step with `"right": true`), so it goes through `InventoryCommon.DisplayItem` and the installed DSItemInfo wrapper. They must not call `GemRB.LoadWindow(5, 'GUIINV')` and `InventoryCommon.UpdateItemDisplay` from a `py` step. Then check the dressed window (background, text frame, scroll bar x) on the window that click opened, take the shot, and keep the real Done press.

- check-done-when: pass - The task has no "Done when" lines; the Do items are met: both scenarios pass on my runs (`harness.py item_info_paper` and `harness.py ds2_item_info_paper --ds2`), and their shots show the window on the DSITEMI paper in ink 113,12,0 with the description inside the rims.
- check-scenarios: fail - Both new scenarios open the item info window from a `py` step that loads GUIINV window 5 and calls `InventoryCommon.UpdateItemDisplay`, a direct call that skips the right click a player uses (and `DisplayItem`), although the harness supports right clicks (`"right": true`).
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds the two new scenario files and changes no existing scenario.
- check-todo-delta: n/a - This is a UI and art task, not a translator task.
- check-followups: pass - The only `.okf/tasks/` change on the branch is this task's own file (M item-info-paper-frame.md); no new task is filed.
