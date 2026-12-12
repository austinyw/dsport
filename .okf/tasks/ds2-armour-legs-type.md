---
type: task
title: 'DS2: body armours typed LEGS'
description: 'Seven DS2 armours (Armor, Chain/Ring/Brigandine/Scale Armor, +3 Chain Armor) get item type 39 (LEGS) from their placement; check whether DS2 placement 10 means body armour and map it to ARMOR if so.'
status: draft
task_state: proposed
parent: items3d-icons-ds2
priority: 6
size: S
touches: [tools/items.py, tests/scenarios/]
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
