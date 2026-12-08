---
type: task
title: 'Let bursts and lines hit their own caster, as in DS1'
description: 'DS1 spares only a cone caster; the port sets PSF_IGNORE_CENTER on every area PRO. Drop it on bursts and lines once the creature AI stops aiming area spells at its own feet.'
status: draft
task_state: open
priority: 7
size: S
depends_on: [/tasks/creature-spell-area-score.md]
touches: [tools/spells.py, tests/scenarios/spell_area_fireball.json]
tags: [creatures, spells]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Let bursts and lines hit their own caster, as in DS1

## Goal
A Fireball, Ice Storm, Stinking Cloud, Flame Strike or Lightning Bolt hurts its caster when the caster stands in the area, as in DS1. Cones keep sparing the caster.

## Context
- [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "DS area and range units" and the area spells bullet: DS1's circle (`612E:2DCC`) and line (`612E:2A99`) take everyone of the allegiance mask in the shape, the caster included; only the cone (`612E:2982`) skips it. The port sets `PSF_IGNORE_CENTER` (sparking flag 16) on every area PRO in `tools/spells.py` `pro()`.
- Why it stays for now: Celgor's Fireball at the sligs in melee killed him in the arena bout (`bout_pacing` failed). Since spell-area-size-check the Fireball radius is 240 px (5 cells), so a cast at an adjacent enemy always catches the caster. DS's AI picks the cell by enemy HP less friendly HP ([creature-spell-area-score](/tasks/creature-spell-area-score.md)); check in yuan-ti `Battle.Ai.cs` (AreaTarget, `6466:0179`) whether the caster counts as friendly HP there.

## Approach
Set `PSF_IGNORE_CENTER` only for `shape == 'C'`; extend `spell_area_fireball` with a caster inside the radius; run `bout_pacing` several times.

## Done when
A scenario shows a Fireball cast at a point 100 px away hurts its caster, and `bout_pacing` still passes.
