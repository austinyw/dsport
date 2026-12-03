---
type: task
title: 'Scenario: a creature casts touch spells only in reach'
description: 'Live check of DSCOMBAT touch gating: a priest creature with Cause Light Wounds etc. casts its touch spells only with an enemy within one DS cell.'
status: draft
task_state: ready
priority: 7
size: S
depends_on: [/tasks/creature-spell-weights.md]
touches: [tests/scenarios/]
tags: [combat, creatures, spells, tests]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Scenario: a creature casts touch spells only in reach

## Goal
A harness scenario shows a creature caster casting a touch spell only when an enemy is in reach.

## Context
- creature-spell-weights (2026-12-03): `tools/dscombat.py` gates each touch spell's roll (Cause Light Wounds 73, Cause Blindness 96, Blood Flow 109, Dehydrate 115, Poison 120) on `Range(NearestEnemyOf(Myself),4)`; `dscombat.py --selftest` checks the blocks exist, and `creature_spell_pick` checks the weighted pick live with Celgor, whose set has no touch spell. Not checked live yet.
- Each cast adds 1 to GLOBAL `DSC<SPIN id>`, so a scenario can count casts per spell. See [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "Casting AI".
- Needs a CRE with a touch spell in its set (`tools/creature_spells.py`, yuan-ti `CreatureRules.SpellSets`), created hostile (`CreateCreature`, `ChangeEnemyAlly`) far from one target, then near it.

## Done when
The scenario shows no touch-spell cast (DSC counters 0) while the nearest enemy is far, and a touch-spell cast once it is adjacent.
