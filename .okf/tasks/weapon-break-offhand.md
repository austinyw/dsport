---
type: task
title: 'Weapon breakage: off-hand weapons'
description: 'DSWeaponBreak.py counts hits only for the equipped main-hand weapon; a breakable weapon in the off-hand slot never breaks on Hard/Hideous.'
status: draft
task_state: done
parent: difficulty-gear-degradation-build
priority: 6
size: S
touches: [gemrb/GUIScripts/darksun/DSWeaponBreak.py, tests/scenarios/]
tags: [rules, combat, items]
verify: [weapon_break_offhand, weapon_break, ds2_weapon_break]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# Weapon breakage: off-hand weapons

## Why
[difficulty-gear-degradation-build](/tasks/difficulty-gear-degradation-build.md) breaks the main-hand weapon only: `DSWeaponBreak.Update` reads `GemRB.GetEquippedQuickSlot` and counts the on-hit flag effects whose source is that weapon. An off-hand club (shield slot) also flags the wielder on its hits (its melee header carries the same effect), but nobody counts them, so it never breaks. Only matters if DS parties dual-wield breakable weapons (DS1/DS2 allow a weapon in the second hand).

## Do
- Also count the off-hand slot's weapon (its own `_seen` entry, keyed by slot), and break it in its own slot.
- Extend `weapon_break` (or a new scenario) with an off-hand club.

## Done when
On Hard an off-hand breakable weapon breaks into Broken Weapon in the off-hand slot with the message; the existing `weapon_break` / `ds2_weapon_break` still pass.

Result (2026-12-12): `DSWeaponBreak.Hands` collects the breakable weapons in the equipped slot and the off-hand (`GetSlots(pc, SLOT_SHIELD, 1)`); `Update` counts each one's hit effects per resref (`_seen[pc] = {resref: count}`; the effects name only their source item, so two of the same weapon share a count and a break picks either hand at random) and breaks the weapon in its own slot (`Broken` entries now carry the slot). New scenario `weapon_break_offhand` (axe main hand, club off-hand, Hard): the off-hand club becomes Broken Weapon in the shield slot with the message, the axe stays; `--prove`: main's game FAIL, this build PASS. `weapon_break` and `ds2_weapon_break` still pass.
