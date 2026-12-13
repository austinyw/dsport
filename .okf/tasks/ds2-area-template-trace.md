---
type: task
title: 'DS2 spells: trace DS2.EXE area templates (walls, Chain Lightning cone)'
description: 'The DS2 walls and Chain Lightning use DS1 template guesses: wall across the facing, one cell thick, the area as length; cone 103 degrees.'
status: draft
task_state: done
verify_none: 'build-time spell tables only: no scenario casts these DS2 spells (the DS2 AI weighs all five 0, spell_area_* are DS1 only); spells.py --selftest reads DS2.EXE''s templates and checks the five spells'' shape, size, thickness, rounds and cone angle at levels 1-9, plus their PROs'' fields (a wrong thickness, shape or round count fails it).'
parent: ds2-spell-walls
priority: 7
size: M
touches: [tools/spells.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS2 spells: trace DS2.EXE area templates

**Opened (agent, 2026-12-06):** follow-up of [ds2-spell-walls](/tasks/ds2-spell-walls.md).

## Goal
The DS2 wall, cone and cloud shapes follow DS2's own area templates, not DS1's.

## Context
- `spells.DS2_AREA` 'W' walls (Prismatic Wall 101, Blade Barrier 209, Firestorm 223) are boxes across the caster's facing, 16 sixteenths thick, as long as the record's area. DS1's walls (template 28, `8BEB:092D`) take their length from the two points the caster gives, and DS1's AI puts both on one cell. Does DS2 do the same?
- Chain Lightning 70 (DS2 target 6) uses Cone of Cold's 103 degrees; DS2's template (power record aoe byte, DS2.EXE's template table) is not traced.
- Incendiary Cloud's 5d2 rounds use the record's duration; DS2's template time (+0xA..+0xC in DS1) may differ.
- creature-spell-sets.md "DS2 walls, chain and cloud" lists the guesses.

## Done when
DS2's template rows for these spells are read from DS2.EXE (offsets written down) and `spells.py --selftest` checks the port's shapes against them.

## Result
Result (2026-12-12): DS2 keeps DS1's record byte +0x17 as the template index; rows are 18 bytes at DS2.EXE file 0x47110 (segment-table entry 0x3D0 = segment 0x41F1), and the size code (file 0x92115, 0x921C3, wall path 0x922E8) is DS1's: a target-2 wall is as long as its two points are apart. Traced rows: Chain Lightning 70 = template 45, cone 5:2 (Cone of Cold's 103 degrees, unchanged); Prismatic Wall 101 = 55 (60 thick, L turns) and Firestorm 223 = 88 (100 thick, 1-round field kept as one pass): `W` boxes now 180 / 300 px thick (was 48); Blade Barrier 209 = 82, a circle (now `B` radius 120 = 360 px, once a round for 3L rounds; was a wall); Incendiary Cloud 94 = 52, a box 160 across by 80 along the facing (now `W`, `DSPW094<L>`; was a circle of 80), 7 rounds. New `spells.ds2_template`, `ds2_template_shape`, `ds2_template_rounds`, `DS2_WALL_THICKNESS`; `selftest_ds2_walls` checks the five against DS2.EXE at levels 1-9 (negative test: thickness 16, Incendiary as a circle and Blade Barrier 2L rounds each failed it). `spells.py --selftest` and `dscombat.py --selftest` ok. Other DS2 area spells that differ from their templates are proposed as [ds2-area-template-boxes](/tasks/ds2-area-template-boxes.md) and [ds2-channel-stench-cone](/tasks/ds2-channel-stench-cone.md). Docs: creature-spell-sets.md "DS2 walls, chain and cloud".
