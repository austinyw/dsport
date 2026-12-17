---
type: task
title: 'Items: named long swords and DS2 javelins, chatchkas, nets get the wrong weapon type'
description: 'items.item_type guesses from the name, so DS2 javelins and chatchkas become bows, nets become chatkchas, and named long swords count as short swords.'
status: draft
task_state: done
verify: [items_base_row_type, ds2_items_base_row_type, items3d_wrong_gear, ds2_items3d_icons, thrown_weapon_chatkcha, ds2_thrown_weapon_dart]
parent: items3d-wrong-gear-model
priority: 6
size: S
depends_on: [/tasks/items3d-wrong-gear-model.md]
touches: [tools/items.py, tools/actors.py, tools/rules.py]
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

## Result (2026-12-17)
- `item_type` decides blades by the base row: dice reaching 8 are a long sword (El's Drinker of both games, Hornblade, Life Stealer, Magic Weapon, Bloodletter, and Magma blade, which the task did not list), 1d4 stays a short sword. A missile row is a sling if blunt, thrown if it has the thrown bit or is not two-handed (Javelin, Chatchka), else a bow. DS2's thrown Daggers are daggers; Trikal and Lotulis are polearms; the Rock is a blunt weapon.
- DS icon, no overlay: javelins, darts, nets, Rock. DS icon, stand-in overlay: Lotulis (halberd) and Life Stealer (sword; DS2 draws a scourge, but its row is the Longsword's). The Trikal takes the halberd render.
- Darts DI00703/732 and Nets DI00708/735 have no OJFF record, so no DS icon was linked: `items.DS2_SPRITES` names their BMP. The match (2086, 2311, 2085) is read off the sprites' look and place in the series, not off a record.
- Found on the way: the quantity of missile weapons without row flag 0x02 is an effect id, so it no longer becomes a stack or a creature's count (Net 137, +1 Chatchka 199, DS1 +1 Chatkcha 121). `thrown_weapon_chatkcha` used a stack of 5 and now throws one.
- A before/after survey of all items of both games shows only these types changing (28 items: 2 DS1, 26 DS2). Proficiency texts in `rules.py` follow the types.
- Verifier fail 1 fixed: the wield steps re-equip with `GemRB.SetEquippedQuickSlot(1, 0)` after `CreateItem` and assert `GetCombatDetails` proficiency and dice: Javelin (106, 1d4; main 104), Trikal (99, 1d10; main 91), DS1 El's Drinker (90, 1d8; main 91). The hold shots are dropped. Both scenarios re-proven (main FAIL, branch PASS).
- Follow-ups (proposed): [missile-item-effect-ids](/tasks/missile-item-effect-ids.md), [items3d-missing-gear-models-ds2](/tasks/items3d-missing-gear-models-ds2.md).

## Verifier

### Verifier fail 1 (2026-12-17)

Reasons: The item conversion is correct, but the in-hand steps of `tests/scenarios/ds2_items_base_row_type.json` prove nothing: `GemRB.CreateItem` into the equipped slot does not refresh the wielded weapon, so `GetCombatDetails` still shows the +1 Longsword (proficiency 90, 1d8) during the Javelin step, and the assert only reads back the resref the step just set. Call `GemRB.SetEquippedQuickSlot(1, 0)` after `CreateItem` (my probe then gave 106 and 1d4 for the Javelin, 99 and 1d10 for the Trikal) and assert the proficiency and dice from `GetCombatDetails` in place of the slot read-back; make the same assert in `items_base_row_type` for El's Drinker, where the combat details are printed but never checked. Either make the hold shots show the in-hand look (they are identical for Javelin and Trikal even after a re-equip) or drop them, then rerun `--prove` and the gate for both games.

- check-done-when: pass - My gate runs passed 17/17 (DS1) and 15/15 (DS2), and my main-versus-branch survey of 799 items changed exactly 28, with every listed item now its own type and either a fitting render or its DS icon.
- check-scenarios: fail - In `ds2_items_base_row_type`, the steps "Player1 wields the Javelin" and "Player1 wields the Trikal" assert only the slot item they just created, while combat details still report the previous weapon and the two hold shots are byte-identical; the icon, type and stack checks are sound and fail on main as declared.
- check-loosened: pass - The only existing scenario edited is `thrown_weapon_chatkcha` (stack 5 to 1), which the task explains by the effect-id finding, and `ds2_thrown_weapon_dart` still covers a stack of 5 staying unconsumed.
- check-todo-delta: n/a - The diff touches item conversion (`items.py`, `actors.py`, `rules.py`), not script translation.
- check-followups: pass - `missile-item-effect-ids` (on-hit effects) and `items3d-missing-gear-models-ds2` (new models) are new scope, since the task itself says to keep the DS icon where no model fits.
