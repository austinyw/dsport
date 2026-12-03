---
type: task
title: 'Lightning Bolt: no second hit from the explosion at the line end'
description: 'A PEF_LINE projectile also runs SecondaryTarget at its end point with the PRO explosion radius (60 px for DSPL040), so an actor near the target point may take the bolt twice.'
status: draft
task_state: open
priority: 6
size: S
depends_on: [/tasks/spell-area-line-cone-scenarios.md]
touches: [tools/spells.py, tests/scenarios/spell_area_line_cone.json]
tags: [creatures, spells]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Lightning Bolt: no second hit at the line end

## Goal
An actor standing at Lightning Bolt's target point takes the bolt once, not once from `LineTarget` and again from the end explosion.

## Context
- [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "Line and cone".
- GemRB `core/Projectile.cpp` (ship source): the explosion code runs `LineTarget()` for `PEF_LINE` and then `SecondaryTarget()` with `ExplosionRadius`; `SecondaryTarget` skips `HasBeenHitRecently` only for walls, so a line target within the radius of the end point is hit twice. `tools/spells.py` `pro()` writes `size * 3 // 2` as the explosion radius for every shape.

## Approach
Add a PC standing on the target point to `spell_area_line_cone` and check the HP loss stays within one 2d6 roll (log the `damage taken` lines or count hits); if it is hit twice, set the line PRO's explosion radius to 0 (check `GetAllActorsInRadius` with radius 0 hits nobody) or the smallest value that still ends the projectile cleanly.

## Done when
`spell_area_line_cone` shows a PC at the line's end hit exactly once.
