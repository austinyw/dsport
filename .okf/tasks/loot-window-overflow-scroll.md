---
type: task
title: 'Loot window: scroll bars when a pile overflows the bone slots'
description: 'Check the bone-framed loot window with a pile of 7+ items and a full backpack: the scroll bars DSLoot places must show, sit inside the frames and scroll.'
status: draft
task_state: proposed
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
