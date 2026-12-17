---
type: task
title: 'DS2: effects for the party books'' level 2-4 priest stubs'
description: 'ds2-default-party-priest-books-higher gave Terrannus and Thy''rokh their captured level 2-4 priest books, but 22 of the new DS2 SPLs are castable stubs (spells.NONE): summons, conjured weapons, terrain and DS-only conditions.'
status: draft
task_state: in-progress
parent: ds2-default-party-priest-books-higher
priority: 6
size: L
depends_on: []
touches: [tools/spells.py, tests/scenarios]
tags: [ds2, spells, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# DS2: effects for the party books' level 2-4 priest stubs

**Opened (agent, 2026-12-12):** follow-up of [ds2-default-party-priest-books-higher](/tasks/ds2-default-party-priest-books-higher.md).

`spells.DS2_SPELLS` now holds every spell of the default party's captured priest books. These still do nothing when cast (`NONE`): 128 Aid, 129 Altruism, 133 Dustdevil, 134 Find Traps, 135 Flame Blade, 136 Hesitation, 138 Music of the Spheres, 142 Spiritual Hammer, 145 Bramblestaff, 153 Magic Vestment, 154 Negative Plane Protection, 155 Plant Growth, 156 Prayer, 158 Remove Curse, 160 Remove Paralysis, 161 Sand Spray, 162 Spike Growth, 163 Stone Shape, 164 Strength of One, 165 Summon Insects, 174 Dust Cloud, 187 Return to Earth. Some ported ones are guesses from 2e rather than traced in DS2.EXE: 130 Barkskin (AC 6), 139/140/157 Resist Fire/Cold and Protection from Fire (50% resistance), 146 Create Smoke (Blind 4 rounds), 170 Condense (3d6 magic).

## Do
- Per spell, read the DS2 power record (catalogue `eff`, dice, area, target) and DS2.EXE's handling of its condition code, then port it the way the level-1 spells were (DS1 namesake where one exists, an opcode, a summon or a conjured weapon).
- A scenario that casts a sample per kind (buff, condition, summon) and checks the effect.

## Justification
The first DS2 party's priests cast these from the first fight; a stub spends the cast and does nothing.
