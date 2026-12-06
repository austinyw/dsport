---
type: task
title: 'Make Lightning Bolt a 10-cell line centred on the target point'
description: 'DS1 Lightning Bolt is a 2.5 x 10 cell box centred on the aimed point along the line of fire; the port PEF_LINE runs from the caster to the point. Find a GemRB projectile setup that matches.'
status: draft
task_state: done
verify: [spell_area_line_cone]
priority: 8
size: M
depends_on: []
touches: [tools/spells.py, tests/scenarios/spell_area_line_cone.json]
tags: [creatures, spells]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Make Lightning Bolt a 10-cell line centred on the target point

## Goal
Lightning Bolt hits who DS1 hits: a box 40 sixteenths (2.5 cells, 120 px) wide and 160 long (10 cells, 480 px), centred on the aimed point, along the caster's line of fire (`612E:2A99`, template 13: width 2, length 8).

## Context
- [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "DS area and range units" (line) and "Line and cone".
- The port's line PRO (`DSPL040`, `PEF_LINE`, speed 20) hits everyone on the path from the caster to the point, plus an explosion of 60 px at its end; so it misses whoever stands up to 5 cells past the point and hits everyone between the caster and the point however far.
- Never modify GemRB: look for a PRO setup that does this (e.g. aim the line at a point 5 cells beyond the target and start it 5 cells before it via the PRO's own options, or a burst of child projectiles in a row, `PAF` / `PEF` flags in `doc/en` and `Projectile.cpp`). If GemRB cannot, write down why and close it.

## Done when
`spell_area_line_cone` shows a PC 4 cells past the aimed point is hit and one between the caster and a point 7 cells away (outside the box) is not, or the task's Result says why GemRB can't.

## Result (2026-12-05)
- GemRB can: the Lightning Bolt PRO (`DSPL040`, `tools/spells.py` `pro('L', 40)`) is now a wall, `PEF_WALL` (0x8000), speed 0. `Projectile::SetupWall` builds a rectangle centred on the target point and turned to the caster's facing: trigger radius (0x204) = length along the facing = 480 px, explosion radius (0x206) = width across = 120 px; `SecondaryTarget` hits whoever's `Pos` lies inside. Explosion count 0 and Delay 30 make it one pass (a wall lasts Delay x count ticks and re-hits a target only after Delay).
- Deviations: the facing is one of 16 orientations (up to 11.25 degrees off the true line), and GemRB scales the box's screen y by 0.75, so a north-south bolt is 360 px on screen (as the port's circles are 16:12). The wall draws nothing (the old `DSBOLT` travel BAM is gone): [spell-line-bolt-visual](/tasks/spell-line-bolt-visual.md).
- `spell_area_line_cone` (bolt from [1980.1060] at [2316.1060], 7 cells east): Player3 4 cells past the point is hit once, Player2 between the caster and the box and Player4 80 px off the line are not. Passed. (A first try put Player3 at [2628.1060], which is not walkable.)
- Concept updated: [creature-spell-sets](/gameplay/creature-spell-sets.md), "DS area and range units".
- Suites after merging main (7baeedfc), 2026-12-06: DS1 136/136 (`pickup_pile` flaky), DS2 19/20 at -j2: `ds2_journal_end` timed out on the D2RG44 trip 3 times while about 14 other GemRB processes were running (see the pitfall on D2RG44 script size). It also failed in main's DS2 baseline at 349ba0d, which is an ancestor of the fork point, and this change only touches PRO files.
