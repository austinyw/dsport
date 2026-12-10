---
type: task
title: 'Difficulty: smarter enemy tactics on Hard and Hideous'
description: 'Add difficulty-gated enemy combat behaviour: more tactical on Hard (focus wounded, keep casters back), much smarter and more careful on Hideous.'
status: draft
task_state: proposed
parent: difficulty-settings
priority: 5
size: L
depends_on: [/tasks/difficulty-settings.md]
touches: [tools/creatures.py, tests/scenarios/]
tags: [rules, combat, ai]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T13:00:00Z
---

# Difficulty: smarter enemy tactics on Hard and Hideous

Split out of [difficulty-settings](/tasks/difficulty-settings.md) (2026-12-10). The level is picked in the Esc menu's Options view (Hard = slider 3, `Difficulty(4)` in scripts; Hideous = slider 4, `Difficulty(5)`).

## Why
Part of the umbrella's Hard and Hideous levels. Enemies use the same combat script (`DSCOMBAT`) at every level.

## Do
- List the current `DSCOMBAT` behaviour ([creature spellcasting](/tasks/creature-spellcasting.md), [creature spell sets](/gameplay/creature-spell-sets.md)).
- Add blocks gated by `Difficulty(4)` / `Difficulty(5)`: e.g. target the weakest or a caster, retreat when badly hurt, casters keep their distance. The user picks the behaviours.
- Keep DS1's own behaviour at Easy and Balanced.

## Done when
Scenarios show the gated behaviour at Hard/Hideous and not at Balanced, and `bout_pacing` still passes.
