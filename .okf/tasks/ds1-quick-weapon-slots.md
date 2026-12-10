---
type: task
title: 'DS1: quick weapon slots stay on the fist after arming a PC'
description: 'The DS1 pregen party starts unarmed and every QuickWeaponSlots entry is the fist (10/11); CreateItem into a weapon slot or EquipMostDamagingMelee did not change quick weapon 1, so the action bar melee/missile buttons cannot show a real weapon.'
status: draft
task_state: proposed
parent: ui-action-bar
priority: 5
size: S
touches: [gemrb/GUIScripts/darksun/DSActionBar.py]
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
