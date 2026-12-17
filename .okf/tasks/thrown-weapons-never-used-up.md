---
type: task
title: 'Check whether thrown weapons (darts, chatkcha) should be used up per throw'
description: 'Self-contained missile weapons (DS1/DS2 Chatkcha, DS2 Darts, Javelin, Dagger with the thrown bit) get a type-2 header with 0 charges, so GemRB (Item::UseCharge) never depletes them: a stack of 24 Darts throws forever. Check what DSUN does per throw and match it.'
status: draft
task_state: done
parent: launcher-ammo-qualifier
priority: 3
size: S
depends_on: []
touches: [tests/scenarios/thrown_weapon_chatkcha.json, tests/scenarios/ds2_thrown_weapon_dart.json, .okf/conversion/item-conversion.md]
verify: [thrown_weapon_chatkcha, ds2_thrown_weapon_dart]
tags: [ds1, ds2, items, combat, fidelity]
---
**Opened (agent, 2026-12-13):** found while working on [launcher-ammo-qualifier](/tasks/launcher-ammo-qualifier.md). GemRB's `Item::UseCharge` returns CHG_NONE when the hit header's `Charges` is 0, so an item is only used up by a shot when its header has charges (the arrows now get 1 charge and depletion 2, CHG_NOSOUND). `items.convert` still writes 0 charges on the type-2 header of every self-contained missile weapon: DS1 Chatkcha (equip 0x12, quantity up to 121), DS2 Darts DI00703 / DI00790 (stacks of 24/5), Javelin, the thrown Dagger DI00707, Chatchka, and the slings and the +2 Rainbow bow (equip 0x02, no ammo bit), which must stay unconsumed. Not checked: what DSUN does with a thrown item after the throw (removed from the stack, dropped on the ground at the target, or kept; a chatkcha returns in the 2e rules).
**Justification:** if DSUN uses up thrown weapons, the port gives endless darts; if it drops them at the target, players lose them in the port only once this is fixed the wrong way.
## Do
- Find what DSUN does with a thrown item after the attack (DS1 612E attack routine near 612E:1FCF, DS2 ovr4 near 0x5D3BA; [Disassembling DSUN.EXE](/reference/dark-sun-data-formats.md)).
- If it consumes them, give the thrown-bit (equip 0x10) headers 1 charge and depletion 2 as the ammo headers have; keep slings and the Rainbow unconsumed.
## Done when
A scenario throws a Dart (DS2) and a Chatkcha (DS1) at a hostile and checks the stack against what DSUN does.

## Result
- Done (2026-12-15): Verified in both DS1 (`DSUN.EXE` `0x58C8F` / `612E:1FCF`, `test word [es:bx], 0x8` at `0x58CC3`) and DS2 (`DSUN.EXE` `ovr4 0x5D3BA`, `test ax, 0x8` at `0x5D3F3`) that `find_and_consume_ammo` only calls `consume_item` (`0x58D61` / `0x5D4A8`) when `IT1R+0x00 & 0x08` (bows: DS1 IT1R 1/69, DS2 `'ALL ' 4` 18). Thrown weapons (`equip = 0x12` or `0x11`, no `0x08` bit) return `999` and are never decremented or dropped; the only other quantity-decrement sites in either EXE are inventory transfer/GPL and UI stack-split. So `tools/items.py` keeping `charges=0, depletion=0` on thrown headers already matches DSUN.
- Documented in `.okf/conversion/item-conversion.md` and added `tests/scenarios/thrown_weapon_chatkcha.json` (DS1) and `tests/scenarios/ds2_thrown_weapon_dart.json` (DS2) with `covers_existing`. DS1 gate 15/15, DS2 gate 13/13.
