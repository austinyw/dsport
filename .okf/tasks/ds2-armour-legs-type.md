---
type: task
title: 'DS2: body armours typed LEGS'
description: 'Seven DS2 armours (Armor, Chain/Ring/Brigandine/Scale Armor, +3 Chain Armor) get item type 39 (LEGS) from their placement; check whether DS2 placement 10 means body armour and map it to ARMOR if so.'
status: draft
task_state: done
parent: items3d-icons-ds2
priority: 6
size: S
touches: []
verify_none: 'investigation proved DS2 placement 10 is genuine leg armour (no code or build input changed)'
tags: [items, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T16:10:00Z
---

# DS2: body armours typed LEGS

**Why:** the DS2 icon report (`work/ds2/src/todo/item_icons.json`, items3d-icons-ds2) lists DI00803 +3 Chain Armor, DI00820 Armor, DI00821 Brigandine Armor, DI00822/DI00823 Ring Armor, DI00824 Chain Armor and DI00851 +1 Scale Armor with type 39 (LEGS): `item_type` maps placement 10 to LEGS as DS1's IT1R does. If DS2's 'ALL ' 4 placement 10 is the body slot (no separate leg armour in DS2), these can only be worn in the LEGS slot and give no body armour level to the figure.

## Do
- Read the DS2 placement byte (`DS2BaseType` +5) of these rows against ref/opends object-formats.md 4.3 and what DS2 equips them as (chest vs legs).
- If it is the body slot, map DS2 placement 10 (or the right value) to ARMOR in `item_type` for DS2 only.
- A DS2 scenario that equips Chain Armor into the armour slot (`HasItemEquiped`) with `--prove`.

## Done when
DS2 body armour equips in the armour slot, or the task records evidence that DS2 really wears these on the legs.

## Result
Verified that DS2 keeps DS1's 3-slot armour system and placement 10 really is leg armour — `tools/items.py`'s `PLACEMENT_TYPE` (`1: ARMOR, 3: BRACER, 10: LEGS`) is already correct for DS2 (no code change needed). DS2's `RESOURCE.GFF TEXT 1000` string pool simply omits "Chest"/"Arm"/"Leg" from the names, so all three slots share names like `"Chain Armor"` and `"Ring Armor"`. Evidence:
1. **`OBJEX.GFF 'ALL ' 4` base types**: DS2 has separate base-type blocks for all three slots — placement 1 chest (`bt=30..34`, AC 1–2: `DI00810`–`DI00814`, `DI00802`, `DI00833`, `DI00834`, `DI00852`, `DI00853`), placement 3 arms (`bt=1..5`, AC 1–2: `DI00815`–`DI00819`, `DI00804`, `DI00850`), and placement 10 legs (`bt=62..66`, AC 1: `DI00820`–`DI00824`, `DI00803`, `DI00851`).
2. **`ITEMS.BIN` DS1→DS2 import table**: maps DS1 chest armours (`1022/1027/1030/1033/1036`, p=1) → DS2 `810/812/811/813/814` (p=1), DS1 arm armours (`1023/1028/1031/1034/1037`, p=3) → DS2 `815/817/816/818/819` (p=3), and DS1 leg armours (`1026/1029/1035/1038`, p=10) → DS2 `820/822/823/824` (p=10).
3. **Sprites (`OBJEX.GFF` BMPs)**: visually inspected 8x upscales of the three `"Chain Armor"` items — `DI00814` (p=1, BMP 2332) is a chest cuirass, `DI00819` (p=3, BMP 2338) is a bent arm guard, and `DI00824` (p=10, BMP 2335) is a strapped leg greave/cuisse.
