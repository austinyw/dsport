---
type: task
title: 'DS2 spells: square and box areas from DS2.EXE templates (Haste, Slow, Bless, Curse, Dispel Magic, Web)'
description: 'Six DS2 area spells are circles in the port, but their DS2.EXE templates are boxes (2:2 squares, Web 160 x 80).'
status: draft
task_state: proposed
parent: ds2-area-template-trace
priority: 7
size: M
touches: [tools/spells.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# DS2 spells: square and box areas from DS2.EXE templates

**Opened (agent, 2026-12-12):** follow-up of [ds2-area-template-trace](/tasks/ds2-area-template-trace.md).

## Goal
DS2's Haste 30, Slow 37, Bless 116, Curse 117, Dispel Magic 151 and Web 25 hit the area DS2.EXE's templates give, not a circle.

## Justification
`spells.ds2_template_shape` (record +0x17, rows at DS2.EXE file 0x47110) reads these as lines that are not turned: templates 12, 15, 29, 30, 10 have width 2, length 2, so each is a square box of the record's area (Slow 160 x 160 sixteenths), centred on the point and turned to the line of fire. The port's circle of radius = area covers a different set of cells (a circle of 160 reaches 160 from the centre, the square only 80 along an axis). Web 25 (template 9) is a quarter-turned box 160 across by 80 along, like Incendiary Cloud.

## Context
- The square: GemRB's `PEF_WALL` box (shape 'W'/'L' in `spells.pro`) can take trigger radius = explosion radius = the area × 3 px. The ally/enemy filters ('A', 'E', 'O') are area flags, and today's wall code sets `PEF_WALL` only for 'L'/'W': a filtered box needs a new shape or flag combination.
- `selftest_ds2_walls` checks only 70, 94, 101, 209, 223; extend the check to every `DS2_AREA` spell with a template once these follow it.
- Ask whether DS1's own Haste/Slow/Bless use the same square templates (DS1 `AREA`, DSUN.EXE file 0x41C10) before changing only DS2.

## Done when
Every `DS2_AREA` spell with a DS2.EXE template matches `ds2_template_shape` in `spells.py --selftest`, and a DS2 scenario shows a square spell hitting a creature in a corner of its square that the old circle missed (or the reverse).
