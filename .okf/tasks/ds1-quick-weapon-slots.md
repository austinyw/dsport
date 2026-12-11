---
type: task
title: 'DS1: quick weapon slots stay on the fist after arming a PC'
description: 'The DS1 pregen party starts unarmed and every QuickWeaponSlots entry is the fist (10/11); CreateItem into a weapon slot or EquipMostDamagingMelee did not change quick weapon 1, so the action bar melee/missile buttons cannot show a real weapon.'
status: draft
task_state: done
parent: ui-action-bar
priority: 5
size: S
touches: [tests/scenarios/ui_action_bar.json]
verify: [ui_action_bar]
tags: [ui, items]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T04:00:00Z
---

# DS1: quick weapon slots stay on the fist after arming a PC

**Found in:** [ui-action-bar](/tasks/ui-action-bar.md) (2026-12-10).

## Goal
When a DS1 PC gets a weapon (picked up, bought, or given by script), its quick weapon 1 (and 2 for a missile weapon) points at it, so the action bar's melee and missile buttons name and use it.

## Justification
The action bar's quick weapon buttons follow `GetPCStats(pc)['QuickWeaponSlots']`; with every entry the fist, the bar cannot show the selected PC's weapon, and the ui-action-bar scenario could only prove "quick slots follow the PC" through quick spells.

## Do
- Find why the slots stay 10/11: CreateItem into `GetSlots(SLOT_WEAPON)` and `EquipMostDamagingMelee` were tried; check how BG2's inventory sets quick weapon slots (`SetEquippedQuickSlot`, `UpdateWeaponSlots`).
- Scenario: arm a PC, check its melee button tooltip names the weapon.

## Result
Not a GemRB bug on the current build; no code change. A probe (repair turned off) showed every real arming path already points quick weapon 1 at the weapon: `GemRB.CreateItem` into weapon slot 1 and a GUI drag (`DragItem`/`DropDraggedItem`) from the backpack both give QuickWeaponSlots (35, 10, ...) and combat slot 35 (was 10, the fist). The earlier attempt most likely created the item in the wrong slot: `GemRB.GetSlots(pc, 256, -1)` lists slot 3 first, not a weapon slot (weapon slots are GUI 10-13). Script `CreateItem` puts the weapon in the backpack (slot 22), and `EquipItem`/`EquipMostDamagingMelee` leave it there (`EquipItem` re-adds to the same slot first; `EquipMostDamagingMelee` only picks among weapon slots), as in BG2. Closing the inventory already refreshes the bar: `harness.py --prove` of a dedicated scenario passed on main too (melee tooltip `FIST` -> `Long Sword`), so the scenario check went into `ui_action_bar` instead: a script gives Player1 a long sword, it is dragged into weapon slot 1 with the inventory open, and the melee tooltip names it after the close (PASS 4/4, 36 s).
