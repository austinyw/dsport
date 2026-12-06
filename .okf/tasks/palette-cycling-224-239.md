---
type: task
title: 'Palette cycling of 224-239 (and 1-15)'
description: 'The DS1 capture shows 224-231 and 232-239 cycling too; only the fire ramp 240-248 cycles in the port.'
status: draft
task_state: proposed
parent: sprite-palette-cycling
priority: 8
size: M
touches: [tools/sprites.py, tools/plain/areasrc.py]
tags: [art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T07:00:00Z
---

# Palette cycling of 224-239 (and 1-15)

## Goal
The other DS1 cycling ranges move like the fire ramp does since [sprite-palette-cycling](/tasks/sprite-palette-cycling.md).

## Context
- DSUN.EXE registers only four cycles at boot: 1-5, 6-10, 11-15 and 240-248, all delay 2, rotating toward higher indexes (opends `docs/reference/dsun-exe-re.md` 4.5.6). The port cycles 240-248 only (`sprites.fire_cycle`, ARE animations from `plain/areasrc.fire_animations`).
- But the region 07 capture pair (`ref/captures/ds1-gog-2026-12-04/dsun_026.png`, `dsun_027.png`, paletted pngs: the live DAC) also shows 224-231 (greens) and 232-239 (greys) rotated: screen index i shows PAL 7's colour of i + 2 in 026 and i + 3 in 027 (opposite direction to the fire ramp, which shows i - 3 then i - 1). So some other code (GPL, or a region load path) arms those two ranges; find it, its delay and which regions use it.
- Several ranges with different lengths need a common frame count (LCM: 8 and 9 = 72 frames), or one animation per range per tile.
- 1-15: check whether any background or sprite pixel uses them in a visible way before converting.

## Done when
A harness shot pair in region 07 shows the 224-239 colours moving.
