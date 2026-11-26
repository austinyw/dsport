---
type: task
title: 'Monsters as full CREs'
description: 'CREs are patched from the demo rabbit; carry DS stats, attacks, saves, level and allegiance properly.'
status: draft
task_state: done
priority: 2
size: L
depends_on: []
touches: [tools/actors.py, tools/ie/formats.py, tools/items.py, tools/vendor/ds1_parsers.py, tools/gen_ids.py, gemrb/override/trigger.ids, tests/scenarios/hostile_turn.json]
tags: [cre, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Monsters as full CREs

## Goal
Result (2026-11-26): done. CREs carry the DS character record's saves, class levels, alignment, abilities, THAC0, AC and HP, attacks per round from attack halves, and a natural-attack weapon ITM (27 `DN*` items). Scenario `hostile_turn` checks a guard's hit does at least 9 HP (1d8+8); all 21 scenarios pass. Left out: equipping carried weapons and armour ([Creature equipment](/tasks/creature-equipment.md)); CRE race and class bytes (the darksun type has no class/race tables yet; chargen task). Initial EA stays neutral: DS fights start only from FIGHT/SET_ALLEGIANCE. Details: [Actor conversion](/conversion/actor-conversion.md).

Creature records reflect DS character/combat records (natural attacks, AC, THAC0, HP, saves).

## Context
Character record layout: `tools/vendor/ds1_parsers.py` (CHARACTER_RECORD_SIZE) and opends object-formats.md.

## Done when
A combat scenario shows DS-like damage numbers.

## Depends on
- Nothing: this task can start now.
