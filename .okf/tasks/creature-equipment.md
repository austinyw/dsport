---
type: task
title: 'Creature equipment'
description: 'Equip the weapons and armour DS1 creatures carry (RDFF slot 255) instead of leaving them in the backpack.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/monsters-full-cre.md]
touches: [tools/actors.py, tools/ie/formats.py]
tags: [cre, combat, items]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T13:30:00Z
---

# Creature equipment

## Goal
Creatures fight with the weapons and wear the armour they carry, as DSUN.EXE does ("with no weapon, the natural attacks"), and use the character record's `attacks_halves` then.

Result (2026-11-26): the best carried melee weapon is worn in weapon slot 0 (DS AI re-equip rule); worn pieces stay worn, legs fold into base AC; scenario `creature_equipment` passes, all 22 scenarios pass. Also fixed a D1RG04 load crash (zero-size exit). Damage is checked by the equipped weapon, not one roll (natural and weapon ranges overlap).

## Context
Almost every carried item has slot 255 (pack) in the RDFF, so what DS equips must be worked out (find where DSUN.EXE readies items at load; dsun-exe-reference.md section 8). Arant (22) carries a long sword, bow, armour and shield but has a 1d2 natural attack. CRE slot words: weapon slots 9-12, armour word 1, shield = weapon-slot 2? check slottype.2da. Today the natural weapon sits in weapon word 9 ([Actor conversion](/conversion/actor-conversion.md)).

## Done when
A scenario shows a weapon-carrying creature attack with its weapon's damage, and its AC includes worn armour.
