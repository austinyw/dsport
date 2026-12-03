---
type: task
title: 'Check the DS spell area and range units against DS1'
description: 'The area projectiles read the catalogue area as a diameter in DS pixels (radius = area * 3 / 2 port px) and the ranges as DS range / 8: both are guesses. Find the real unit in DSUN.EXE or DS1 play and fix tools/spells.py.'
status: draft
task_state: open
priority: 6
size: M
depends_on: [/tasks/spell-area-projectiles.md]
touches: [tools/spells.py]
tags: [creatures, spells]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Check the DS spell area and range units against DS1

## Goal
Spell areas and ranges in the port match DS1: find how DSUN.EXE uses the SPIN area (+ which offset) and range fields (radius or diameter, pixels or cells, cone width, line length), and set the PRO explosion radius, cone width, line length and the SPL ranges in `tools/spells.py` to match. Also check whether a DS1 area spell hits its own caster (the port spares it, PSF_IGNORE_CENTER, so Celgor survives his own Fireball in the arena bout).

## Context
- [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "Spell files": the current guesses (radius = area * 3 / 2 px, a DS cell is 48 port px; range = DS range / 8; cone 90 degrees; a line runs to the target, not 40 long).
- Catalogue: `ref/opends/docs/catalogues/spell-catalogue-ds1.md` (Fireball 80, Ice Storm 80, Stinking Cloud 40, Flame Strike 20, Lightning Bolt 40, Cone of Cold 40/level).
- Exe reference: `ref/yuan-ti/.github/instructions/dsun-exe-reference.md` (no spell area notes yet; the trap code at `612E:0000` takes a radius in cells, which may be the same helper).

## Done when
The concept states the DS unit with an exe address or a DS1 observation, and `spell_area_fireball` still passes with the corrected sizes.
