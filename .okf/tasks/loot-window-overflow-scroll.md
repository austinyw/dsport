---
type: task
title: 'Loot window: scroll bars when a pile overflows the bone slots'
description: 'Check the bone-framed loot window with a pile of 7+ items and a full backpack: the scroll bars DSLoot places must show, sit inside the frames and scroll.'
status: draft
task_state: done
verify: [loot_overflow_scroll, ds2_loot_overflow_scroll, loot_bone_frame, ds2_loot_bone_frame]
parent: loot-window-bone-frame
priority: 6
size: S
touches: [gemrb/GUIScripts/darksun, tests/scenarios]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# Loot window: scroll bars when a pile overflows the bone slots

**Opened (agent, 2026-12-12):** follow-up of [loot-window-bone-frame](/tasks/loot-window-bone-frame.md).

## Why
`DSLoot.py` shows the pile scroll bar (control 52, right of the third slot column, before the pole) only when the pile holds more than 6 items, and the backpack one (53, under the gold label) only when the backpack has more than 4 slots in use. Both scenarios of the parent open one-item piles with nothing to scroll, so neither bar has been seen: its demo art may not fit the 21 px gap or clash with the bone.

## Do
- A scenario (DS1 and DS2) that fills a pile with 7+ items (`GemRB.ChangeContainerItem` drops, or a test ARE pile) and gives the PC 5+ backpack items, opens it, shots it, scrolls the pile (the scroll bar or the wheel) and takes the 7th item.
- Fix the bars' place or art if they look wrong (DS has scroll-bar art in BMP 13007, cut by `storeui`).

## Done when
The shot shows both bars inside the bone frames, the 7th item can be taken, all scenarios pass.

## Result
- **Scenarios** `loot_overflow_scroll` (DS1, D1RG0F's ring pile) and `ds2_loot_overflow_scroll` (D2RG01's pile PK3212_1): Player1 gets 11 distinct items, opens the pile by a real click and drops 6 into it through the open window (`GemRB.ChangeContainerItem(0, slot, 0)`, as `Container.DropItemContainer`): pile 7 items, backpack 5. Both bars are shown; probe (DS1) pile bar 52 at x 296-317, y 69-186 (the frame's slots end at x 293, the pole starts past 317), backpack bar 53 at x 699-720, y 89-158 (between the gold label and Done). `SetValue(1)` on bar 52 (what a drag ends with) sets `LeftTopIndex` 1: the slider moved down (shots compared: they differ only in the bar's column, x 20-28 of the crop) and the second row starts with the 7th item; a real click on slot 3 took it (`PartyHasItem`, no longer in the pile). Both pass, DS1 and DS2; `loot_bone_frame` / `ds2_loot_bone_frame` still pass.
- **Bars**: the demo's scroll bar art (21 px) fits the gap right of the third slot column and the backpack column as placed; no move needed.
- **Fixed**: the demo's backpack icon (control 54, 64x64 at window (251,25), the encumbrance labels' parent; Container.py shades it when the backpack is full) was left visible by DSLoot and lay over the pile frame's top bar, above the scroll bar (seen in the probe of all controls and the shot). `DSLoot.Dress` hides it with the container icon; the scenarios assert it stays hidden.
- **Follow-up** (proposed): [loot-window-ds-scrollbar](/tasks/loot-window-ds-scrollbar.md): the bars are the demo's gold art, the store's are DS stone (`DSSCRL`).
