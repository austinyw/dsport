---
type: task
title: 'Upstream: equipping a worn item with no animation code clears the shield overlay'
description: 'Inventory::EquipItem calls UpdateShieldAnimation for every SLOT_EFFECT_ITEM item whose code is not an armour level (rings, boots, belts too), blanking ShieldRef; check it in a BG game and open an issue/PR if it reproduces.'
status: draft
task_state: proposed
parent: sprite3d-armour-clears-shield
priority: 8
size: S
depends_on: []
touches: []
tags: [upstream, items, equipment]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Upstream: equipping a worn item with no animation code clears the shield overlay

Found in [armour clears shield](/tasks/sprite3d-armour-clears-shield.md). dsport works around it with ITM code `1A` on every worn type (`tools/items.py` `WORN_CODE`).

## Facts
- `gemrb/core/Inventory.cpp` (0.9.5 ship tree :1052-1064, master :1043-1055), `EquipItem`, `case SLOT_EFFECT_ITEM`: `armorLevel = AnimationType[0] - '1'`; outside 0-3 it calls `UpdateShieldAnimation(itm)`, which `SetUsedShield(itm->AnimationType)`: an empty code blanks `ShieldRef` and the offhand overlay.
- SLOT_EFFECT_ITEM (slottype.2da EFFECT 1) is not only the armour slot: gloves, rings, amulet, belt, boots, cloak use it too. So in any game, putting on a ring with an empty code during play would hide the shield until it is re-equipped (on load the shield slot equips after them, hiding it).
- Not checked in a BG game; BG rings may have a blank code (check an ITM 0x22). Maybe the call is meant for PST/IWD robes; read the git blame first.

## Steps
1. Check BG1/BG2 data: which worn non-armour ITMs have a blank or non-'1'..'4' code.
2. If it reproduces (shield vanishes after equipping a ring in the GemRB demo or BG), open an issue and a PR limiting the shield update to the armour slot or to items with a code, per the upstream PR workflow (two tasks: work + `-submit`).

## Done when
Either an upstream PR is ready for review, or the task notes why GemRB's behaviour is intended.
