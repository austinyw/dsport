---
type: task
title: 'Make Lightning Bolt a 10-cell line centred on the target point'
description: 'DS1 Lightning Bolt is a 2.5 x 10 cell box centred on the aimed point along the line of fire; the port PEF_LINE runs from the caster to the point. Find a GemRB projectile setup that matches.'
status: draft
task_state: open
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
