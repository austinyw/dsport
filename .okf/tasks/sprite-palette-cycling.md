---
type: task
title: 'Palette-cycling sprite colours'
description: 'DS cycles palette entries 240-252 (fire, water); our BAMs hold them still.'
status: draft
task_state: in-progress
priority: 7
size: M
depends_on: [sprite-palettes.md]
touches: [tools/sprites.py, tools/actors.py]
tags: [art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T05:00:00Z
---

# Palette-cycling sprite colours

## Goal
Sprites whose pixels use the cycling entries (240-252: the fire ramp 240-248 in PAL 1, greens/greys 249-252) animate like DS's palette cycling.

## Context
- [Sprite palettes](/tasks/sprite-palettes.md) gave placed sprites their region's palette; the cycling entries keep the region's base colours.
- GemRB BAMs have one fixed palette and no palette cycling, so the native way is frames: for a static sprite (one frame, e.g. braziers, torches), write a cycle of N frames, each with the pixels at 240-248 shifted by one step through the ramp (same palette, remapped indices). About 1761 OBJEX bitmaps touch 240-252.
- First find DS's cycle: which entries rotate, in which direction and at what rate (DSUN.EXE palette code, or a capture).

## Evidence (2026-12-04)
The DS1 capture of region 07 (`ref/captures/ds1-gog-2026-12-04/dsun_026.png` vs `dsun_027.png`, and against GPLDATA PAL 7) differs from the stored palette only in indexes 224-248, the same colours shifted: these are the cycling ranges. Compare 026 and 027 (taken one second apart) index by index to read the cycle lengths and direction ([DS1 screen captures](/reference/ds1-captures.md)).

## Done when
A harness shot pair (two moments) shows a fire sprite's colours moving.

## Depends on
- [sprite-palettes](/tasks/sprite-palettes.md)
