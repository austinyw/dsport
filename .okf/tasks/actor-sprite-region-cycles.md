---
type: task
title: 'Region palette cycles in static actor sprites'
description: 'Static DS1 actor sprites cycle only the fire ramp 240-248; the region RDAT ranges (224-239) and the boot 1-15 bands stand still on them.'
status: draft
task_state: proposed
parent: palette-cycling-224-239
priority: 8
size: M
touches: [tools/sprites.py, tools/actors.py]
tags: [art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# Region palette cycles in static actor sprites

## Goal
A static DS1 sprite placed in a region (drawn with GPLDATA PAL <region>) cycles the same ranges the background does there.

## Context
- [palette-cycling-224-239](/tasks/palette-cycling-224-239.md) made the background cycle every DS1 range: `sprites.BOOT_CYCLES` plus `sprites.region_cycles(resource, rid)` (RDAT bytes 0-5), one ARE animation per tile and range (`plain/areasrc.cycle_animations`), each range at its own speed (`sprites.cycle_steps`).
- `actors.py` builds static actors with `sprites.static_bam(..., cycle=not ds2)`, which only remaps 240-248 (`sprites.fire_cycle`). OBJEX sprites use 224-239 (the region tint) a lot, and the region 07 capture (`ref/captures/ds1-gog-2026-12-04/dsun_026.png`/`027`) shows 16 cycling indexes on screen while that region's background has only 4 tiles with 224-239 pixels: most of what moves there is probably sprites.
- One BAM has to hold every range of the sprite, but the ranges have different frame counts (8 colours delay 2: 13 frames, 9 colours delay 2: 15), so either a common timeline (LCM is too long: 195 frames; rounding every delay-2 range to one turn a second is 12 % off for 8 colours) or a separate overlay. The BAM must be per region (palette and ranges differ), check how actors.py shares BAMs between regions first.

## Done when
A harness shot pair in region 07 shows a placed sprite's 224-239 pixels moving.
