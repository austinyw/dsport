---
type: task
title: 'Step back before a cast on every difficulty, at DS1''s StepBackRange?'
description: 'DS1 TrySpells steps a caster back whenever its target is within StepBackRange (5 cells); the port does it only on Hard and Hideous (difficulty tactic 3) within about 2 cells. Decide whether Easy/Balanced get it and which range.'
status: draft
task_state: proposed
parent: creature-spell-range-stepback
priority: 7
size: S
touches: [tools/dscombat.py, gemrb/baf/DSCOMBAT.baf, gemrb/baf_ds2/DSCOMBAT.baf, tests/scenarios/]
tags: [combat, creatures, spells, ai, needs-decision]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# Step back before a cast on every difficulty, at DS1's StepBackRange?

## Goal
The user decides whether DSCOMBAT's step back before a cast follows DS1 on every difficulty, and the port then does what was picked.

## Justification
[creature-spell-range-stepback](/tasks/creature-spell-range-stepback.md) asked for DS's step back, but the user's difficulty picks of 2026-12-11 ([difficulty-tactical-ai](/tasks/difficulty-tactical-ai.md), item 3, built in [difficulty-tactical-ai-build](/tasks/difficulty-tactical-ai-build.md)) already made it a Hard/Hideous tactic (`step_blocks`, `STEP_RANGE` 6 Range units, about 2 DS cells, `STEP_TIME` 2 s). Overriding that on Easy/Balanced is the user's call, so that task left it alone.

## Context
- DS1 (yuan-ti `Battle.Ai.cs` `TrySpells`, `CombatRules.StepBackRange` = 5): with its target within 5 cells and movement points to spare, a caster flees (order mode 1) first and casts the next turn, on every difficulty. 5 DS cells = 240 px = 15 Range units.
- Options: (a) keep as is (Hard/Hideous, about 2 cells); (b) Hard/Hideous at DS's 5 cells; (c) every difficulty at 5 cells (DS1 behaviour), Hard/Hideous unchanged or longer.
- Check any change against `bout_pacing` (Celgor fights the sligs in melee: a longer step back delays every cast) and `difficulty_tactics` (its Balanced "never steps back" check).

## Done when
The user's pick is in `tools/dscombat.py`, the BAFs are regenerated, and `difficulty_tactics`, `bout_pacing` and `creature_spell_pick` pass.
