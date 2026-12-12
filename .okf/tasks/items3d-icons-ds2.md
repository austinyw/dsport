---
type: task
title: 'Art 3D: rendered item icons for DS2 items'
description: 'Give DS2 items of a modelled type the art/items3d renders (inventory and ground icons), as DS1 has since items3d-icons.'
status: draft
task_state: done
verify: [ds2_items3d_icons, items3d_icons]
parent: items3d-icons
priority: 8
size: S
depends_on: [/tasks/items3d-icons.md]
touches: [tools/items.py, tools/build_ds2.py, tests/scenarios/]
tags: [art, items, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T22:30:00Z
---

# Art 3D: rendered item icons for DS2 items

**Why:** items3d-icons switched only DS1 (its scope); `items.convert` skips `gear_look` when `game.ds2`. DS2 figures carry the same gear overlays (spear `SP` exists only in DS2), so its inventory still shows DS sprites next to rendered figures.

## Do
- Drop the `ds2` guard in `items.convert` (the `gear_look` and `kept` lines), check DS2's type mapping (DS2BaseType) picks the right models, and pass a report path from `build_ds2.py`.
- A DS2 scenario like `items3d_icons` (a spear, a sword, a shield), with `--prove`.

## Done when
DS2 modelled items show the renders in the inventory and on the ground, and the gate passes for DS2.

## Result
**Done (agent, 2026-12-12):** `items.convert` no longer skips `gear_look` / the kept list for DS2, and `build_ds2.py` writes `work/ds2/src/todo/item_icons.json`. DS2's type mapping (`item_type` over `DS2BaseType`, name fragments) picks the models: 107 of 522 DS2 ITMs use renders, 15 looks (axe, bow/own, chatkcha, dagger, halberd, helmet, mace bone/steel/wood, shield/own, shortsword, sling/own, spear (`SP`, Double Spear), staff/own, sword); 415 keep `DIB` (armour, ammo, rings, misc). DS icon BAMs 435 -> 365. ITM check: DI00602 Double Spear DIXSPS/DIYSPS, DI00603 Longsword DIXS1S/DIYS1S, DI00840 Shield DIXD3O/DIYD3O, DI00700 Bow DIXBWO/DIYBWO, DI00824 Chain Armor DIB2335. Scenario `ds2_items3d_icons` (inventory shot shows the renders, ground shot the dropped spear and sword) PASS; `--prove`: main's game FAIL, this build PASS. Doc: item-conversion.md "Rendered icons" and "DS2". Follow-up: [ds2-armour-legs-type](/tasks/ds2-armour-legs-type.md) (seven DS2 body armours come out as LEGS, type 39, in the report).
