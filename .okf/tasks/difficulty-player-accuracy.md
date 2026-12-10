---
type: task
title: 'Difficulty: party hit and spell accuracy per level'
description: 'Give the party a to-hit bonus on Easy and a small malus on Hard and Hideous, and make enemy saves against party spells easier or harder to match.'
status: draft
task_state: proposed
parent: difficulty-settings
priority: 6
size: M
depends_on: [/tasks/difficulty-settings.md]
touches: [tools/difficulty.py, gemrb/override/difflvls.2da, tests/scenarios/]
tags: [rules, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T13:00:00Z
---

# Difficulty: party hit and spell accuracy per level

Split out of [difficulty-settings](/tasks/difficulty-settings.md) (2026-12-10). The level is picked in the Esc menu's Options view (`DSOptions.DIFFICULTIES`: Easy = slider 1, Balanced 2, Hard 3, Hideous 4); monster to-hit and enemy damage per level already come from `tools/difficulty.py`.

## Why
The umbrella goal: on Easy players hit (weapons and spells) more often; on Hard a slight malus. Today `DSDIFF` drops its bonus on party members, and the `SAVES` row of `difflvls.2da` is GemRB's own (0/-4/-2/0/0/0).

## Do
- Check what the `SAVES` row does in GemRB 0.9.5 (whom it applies to) before choosing a mechanism ([GemRB reference](/reference/gemrb-reference.md)).
- Weapons: a party to-hit effect per level (opcode 54, timing 9, removable by `DSDIF0`).
- Spells: enemy save bonus/malus against party spells by level, by the native row if it fits.
- Values from the user (e.g. Easy +1, Hard -1, Hideous -1).

## Done when
A party member's to-hit and an enemy's save change with the level; a scenario covers Easy and Hard.
