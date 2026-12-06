---
type: task
title: 'Scenario: a creature casts touch spells only in reach'
description: 'Live check of DSCOMBAT touch gating: a priest creature with Cause Light Wounds etc. casts its touch spells only with an enemy within one DS cell.'
status: draft
task_state: done
priority: 7
size: S
depends_on: [/tasks/creature-spell-weights.md]
touches: [tests/scenarios/]
tags: [combat, creatures, spells, tests]
verify: [creature_spell_touch]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Scenario: a creature casts touch spells only in reach

## Goal
A harness scenario shows a creature caster casting a touch spell only when an enemy is in reach.

Result: `creature_spell_touch` passes 3 of 3: the Visionary (D1C00114) rolls only Hold Person while the party is 320 px off (DSC073 0), and rolls and casts Cause Light Wounds once in reach.

## Context
- creature-spell-weights (2026-12-03): `tools/dscombat.py` gates each touch spell's roll (Cause Light Wounds 73, Cause Blindness 96, Blood Flow 109, Dehydrate 115, Poison 120) on `Range(NearestEnemyOf(Myself),4)`; `dscombat.py --selftest` checks the blocks exist, and `creature_spell_pick` checks the weighted pick live with Celgor, whose set has no touch spell. Not checked live yet.
- Each cast adds 1 to GLOBAL `DSC<SPIN id>`, so a scenario can count casts per spell. See [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "Casting AI".
- Needs a CRE with a touch spell in its set (`tools/creature_spells.py`, yuan-ti `CreatureRules.SpellSets`), created hostile (`CreateCreature`, `ChangeEnemyAlly`) far from one target, then near it.

## Done when
The scenario shows no touch-spell cast (DSC counters 0) while the nearest enemy is far, and a touch-spell cast once it is adjacent.

## Result (2026-12-06)
Scenario `tests/scenarios/creature_spell_touch.json` (`covers_existing`: the gating is already on main). No Templar CRE was needed: the Visionary D1C00114 has set 3 (Cause Light Wounds x3, Hold Person x2; `strings` over the built `D1C*.CRE`: 00017, 00043, 00077, 00114 and 00321 know DSSP073, 00077 with no casts). In D1RG1E (no other caster, so the shared GLOBAL `DSR<id>` rolls are its alone) it is created about 320 px west of the party and made hostile with `ChangeEnemyAlly`. First round: DSR087 12, DSR073 0 (set to 99 before, so block R ran and the Cause Light Wounds roll block did not), DSC073 0. Later, in reach and with both Hold Persons cast: DSR073 8, DSC073 1. 3 of 3 runs passed, about 26 s each.
- Harness Range() cannot be evaluated from the area context (DSHarness `_RANGE`), so "in reach" is shown by DSR073 > 0: that roll block is only reached through `Range(NearestEnemyOf(Myself),4)`.
- A first try spawned it 350 px east, inside the wall of the starting room; it never saw the party and never rolled.
