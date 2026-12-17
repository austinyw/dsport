---
type: task
title: 'Items: named long swords and DS2 javelins, chatchkas, nets get the wrong weapon type'
description: 'items.item_type guesses from the name, so DS2 javelins and chatchkas become bows, nets become chatkchas, and named long swords count as short swords.'
status: draft
task_state: proposed
parent: items3d-wrong-gear-model
priority: 6
size: S
depends_on: [/tasks/items3d-wrong-gear-model.md]
touches: [tools/items.py]
tags: [items, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# Items: named long swords and DS2 javelins, chatchkas, nets get the wrong weapon type

**Why:** the item survey for [items3d-wrong-gear-model](/tasks/items3d-wrong-gear-model.md) (both games, every weapon's base row, damage bits and gear look) showed more wrong types outside that task's list. The type sets the proficiency, the icon render and the overlay in hand.
- DS2 Javelin (DI00702, DI00748, DI30023; row 59) and Chatchka (DS2's spelling: DI00704, DI00733, DI31213; row 25) have equip 0x02 without the thrown bit 0x10, so they become BOW and show a bow.
- DS2 Darts (row 43), thrown Dagger (row 99) and Net (row 71) are DART and show a chatkcha.
- DS2 rows shared with the Longsword (97) come out as SMSWORD when the name lacks "sword": El's Drinker DI00681, Life Stealer DI00682, Magic Weapon DI00684. Check Bloodletter DI30037 (row 13, 1d8) too.
- DS1 +2 El's Drinker DI30001 shares row 47 with +4 Dragonsbane (BGSWORD) but is SMSWORD. DS1 +1 Hornblade DI02270 is SMSWORD because "blade" matches before the list's "hornblade" entry.
- DS2 Trikal (1d10 pierce) and Lotulis (2d4, two-handed) are SMSWORD; Rock DI08500 is SMSWORD.

## Do
- Decide each type from the base row (shared rows, damage bits, dice) and the DS sprite, then fix `item_type`.
- Where no model fits the new type or object (javelin, net, dart, rock), keep the DS icon (`items.NO_MODEL`).

## Done when
None of the listed items has a type or render of a different weapon, a scenario for each game checks them, and the gate passes.
