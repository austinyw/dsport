---
type: task
title: 'Creature AI rolls only spells in range and steps back before casting'
description: 'DS TrySpells: roll only spells whose target is in the spell''s range, and a caster within StepBackRange of its target steps back first. Both can be written in BAF with Range from the caster.'
status: draft
task_state: in-progress
parent: creature-spell-area-score
priority: 7
size: M
depends_on: [/tasks/creature-spell-weights.md]
touches: [tools/dscombat.py, gemrb/baf/DSCOMBAT.baf, gemrb/baf_ds2/DSCOMBAT.baf, tests/scenarios/]
tags: [combat, creatures, spells, ai]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# Creature AI rolls only spells in range and steps back before casting

## Goal
DSCOMBAT's roll leaves out a spell whose target is out of its range, and a caster too close to its target steps back before it casts, as DS's `TrySpells` does.

## Context
- Split off [creature-spell-area-score](/tasks/creature-spell-area-score.md) (2026-12-06). Unlike the area check, both measure from the caster, so stock GemRB's `Range(NearestEnemyOf(Myself),n)` expresses them.
- Range gate: add `Range(NearestEnemyOf(Myself),n)` to each spell's roll block in `tools/dscombat.py` (as the touch spells already do with `TOUCH_RANGE`). n comes from the SPL range (`spells.ie_range`, per caster level; GemRB's `Range` unit is search-map cells, see `TOUCH_RANGE`). Today `SpellRES` walks into range.
- Step back: DS `StepBackRange` (yuan-ti `Battle.Ai.cs` `TrySpells`; the value is not in the notes yet, so read it from yuan-ti or DSUN.EXE). A BAF block before the cast, for example `RunAwayFrom(NearestEnemyOf(Myself),ticks)`, then cast on the next round. Check this against `bout_pacing` (Celgor in melee with the sligs).

## Done when
A scenario shows a caster not rolling an out-of-range spell and stepping back from an adjacent enemy before it casts. `bout_pacing` and `creature_spell_pick` still pass, and `dscombat.py --check` / `--selftest` pass.
