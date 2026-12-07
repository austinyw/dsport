---
type: task
title: 'Items: drop the 1A animation code on non-armour worn items now that EquipItem keeps the shield'
description: 'tools/items.py gives rings, amulets, belts, boots, cloaks, bracers and legs WORN_CODE 1A only so 0.9.5 Inventory::EquipItem does not blank the shield overlay; GemRB #2639 (on ship-install since ship-merged-upstream-fixes-1206) skips blank codes, so those items can keep a blank code as in the IE games.'
status: draft
task_state: open
priority: 5
size: S
depends_on: [/tasks/ship-merged-upstream-fixes-1206.md]
touches: [tools/items.py, tests/scenarios/pilot/sprite3d_armour_shield.json]
tags: [items, sprite3d, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-07T00:00:00Z
---

# Items: blank animation code for non-armour worn items

## Context
- [sprite3d-armour-clears-shield](/tasks/sprite3d-armour-clears-shield.md) (2026-12-05) found that 0.9.5 `Inventory::EquipItem` treats every SLOT_EFFECT_ITEM item whose code is not an armour level as a shield and blanks `ShieldRef`, so `tools/items.py` gives all `WORN_TYPES` `WORN_CODE = '1A'` (armour level 0).
- GemRB #2639 ([upstream-equip-item-clears-shield](/tasks/upstream-equip-item-clears-shield.md)) skips blank codes; it is on `ship` since `ba4a34ec6` ([ship-merged-upstream-fixes-1206](/tasks/ship-merged-upstream-fixes-1206.md)). Per [Port decisions](/decisions/port-decisions.md) "GemRB version", the workaround goes now.
- Armour itself keeps an armour-level code (`1A`, or `2A`-`4A` once rendered armour levels exist): only the non-armour worn types (BRACER, RING, AMULET, BELT, BOOT, CLOAK, LEGS) go back to blank, as in BG/IWD.

## Done when
Non-armour worn items are built with a blank `AnimationType`, armour keeps `1A`, `sprite3d_armour_shield` (run by hand, it needs rendered BAMs) shows the shield kept after equipping a ring on `ship-install`, and `harness.py --all` passes.
