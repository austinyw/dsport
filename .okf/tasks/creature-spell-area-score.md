---
type: task
title: 'Creature AI aims area spells where they catch the most enemy HP'
description: 'Port DS AreaTarget (6466:0179) for creature casters: score cells near the target by enemy HP less friendly HP, skip a spell with nowhere worth it, step back before casting.'
status: draft
task_state: ready
priority: 7
size: M
depends_on: [/tasks/creature-spell-weights.md]
touches: [tools/dscombat.py, gemrb/baf/DSCOMBAT.baf, tests/scenarios/]
tags: [combat, creatures, spells, ai]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Creature AI aims area spells where they catch the most enemy HP

## Goal
Creature casters place area spells as DS does, not always on the nearest enemy.

## Context
- [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "Casting AI": since creature-spell-weights (2026-12-03) `tools/dscombat.py` writes DSCOMBAT, which picks by `SpellWeights` (rolls in one script pass) and casts every spell with `SpellRES` at `NearestEnemyOf(Myself)`.
- DS (yuan-ti `Battle.Ai.cs` `AreaTarget`, DSUN.EXE `6466:0179`): self and helpful touch spells on itself; otherwise, of the cells within 2 of the target in sight and range, the one whose area holds the most hit points of the other side; a monster scores enemy HP less its own side's, a party-side caster only cells with no allies and enemy HP above |weight| / 2 (32 for non-members). No such cell: the spell is skipped in the roll (and with none left the caster drops its target). Also `TrySpells`: a caster within `StepBackRange` of its target first steps back.
- Each spell's range is not gated either (SpellRES walks into it); DS only rolls spells whose cell is in range.
- Native first: a GemRB area check may need a new trigger (e.g. counting enemies near a point); check what IE/GemRB triggers can express (`NumCreatureGT` around a target, `Range`) before an engine change.

## Done when
A scenario shows a monster caster not casting an area spell where it would mostly hit its own side, and `bout_pacing` / `creature_spell_pick` still pass. Also count Celgor's wins in `bout_pacing` (about 2 in 3 before: [bout-pacing-celgor-dies](/tasks/bout-pacing-celgor-dies.md)) and say whether DS's aim changes that; the scenario accepts either winner.
