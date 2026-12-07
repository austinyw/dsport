---
type: task
title: 'Upstream: a worn item with a non-armour animation code still replaces the shield overlay'
description: 'After pr-equip-item-shield, Inventory::EquipItem still sends worn (SLOT_EFFECT_ITEM) items with a code that is not an armour level to UpdateShieldAnimation, and removing them never restores the shield; check whether any game relies on it before proposing a fix.'
status: draft
task_state: rejected
rejected_reason: 'Not related to the port and not critical (user, 2026-12-06; user-answers-2026-12-06c)'
parent: upstream-equip-item-clears-shield
priority: 8
size: S
depends_on: [/tasks/upstream-equip-item-clears-shield-submit.md]
touches: []
tags: [upstream, items, equipment]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T12:00:00Z
---

# Upstream: a worn item with a non-armour animation code still replaces the shield overlay

Found by `/code-review medium` of `pr-equip-item-shield` ([upstream-equip-item-clears-shield](/tasks/upstream-equip-item-clears-shield.md)), which only skips blank codes.

## Facts
- `Inventory::EquipItem`, `case SLOT_EFFECT_ITEM`: a code whose first char is not `'1'..'4'` and not blank calls `UpdateShieldAnimation(itm)` and sets `ShieldRef` to the worn item's code. `RemoveSlotEffects`' SLOT_EFFECT_ITEM case only resets `IE_ARMOR_TYPE`, so taking the item off leaves that `ShieldRef` until the shield is re-equipped.
- Stock data with such codes: BG2:EE `DASBOOT` (boots, `r\0`). BG:EE and IWD have none (scan in the parent task). PST, IWD2 and BG2 classic data not checked.

## Steps
1. Scan PST:EE and IWD2 worn items for non-blank, non-armour codes; read the 2006 commit bbc23d81c for the branch's purpose.
2. Reproduce with `tools/gemrb_ring_shield_bgee_test.py <install> <name> <BG2:EE dir> DASBOOT 128` (KHALID may need another CRE in BG2:EE).
3. If it reproduces and nothing relies on it, propose dropping the shield update for worn slots (separate upstream PR, two tasks).

## Done when
Either an upstream PR is ready, or the task notes why the behaviour is intended or harmless.
