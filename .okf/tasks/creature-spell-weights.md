---
type: task
title: 'Creature AI picks spells by DS weights and target type'
description: 'Port the DS creature AI spell choice (SpellWeights, target types) into DSCOMBAT instead of its fixed strongest-first order; touch spells should walk into range.'
status: draft
task_state: open
priority: 6
size: M
depends_on: [/tasks/creature-spell-ai.md]
touches: [gemrb/baf/DSCOMBAT.baf, tests/scenarios/]
tags: [combat, creatures, spells, ai]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:00:00Z
---

# Creature AI picks spells by DS weights and target type

## Goal
Casters choose spells the way DS does (weights per spell, target type), not DSCOMBAT's fixed order.

## Context
- Now: [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "Casting AI": a fixed order, kill / big damage first, every spell at the nearest enemy, cast with `StopMoving()` + `SpellRES` since spellres-bout-stuck (2026-12-03; range walk, disruption).
- DS: `SpellWeights` (174 entries) and the AI's target choice in yuan-ti `CreatureRules.cs`; DSUN.EXE reference "The AI".
- Psionic sets are not cast at all yet (DSPS stubs).
- Native first: weighted random can be BG-style `RESPONSE #w` blocks; range per spell via `Range(NearestEnemyOf(Myself),n)` triggers, or SpellRES's own range walk (DSCOMBAT uses SpellRES since [spellres-bout-stuck](/tasks/spellres-bout-stuck.md)).

## Done when
A scenario shows a caster picking by DS's weights (e.g. over several casts the mix follows the weights) and touch spells cast only in reach; `bout_pacing` still passes.
