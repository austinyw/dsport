---
type: task
title: 'DS2 spells: trace DS2.EXE area templates (walls, Chain Lightning cone)'
description: 'The DS2 walls and Chain Lightning use DS1 template guesses: wall across the facing, one cell thick, the area as length; cone 103 degrees.'
status: draft
task_state: proposed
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
