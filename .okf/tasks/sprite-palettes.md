---
type: task
title: 'Region-tinted and cycling sprite palettes'
description: 'Sprites use PAL 1 colours for the region-tinted (96-111) and palette-cycling (240-252) ranges.'
status: draft
task_state: done
priority: 5
size: M
depends_on: []
touches: [tools/sprites.py, tools/actors.py, tools/region.py, tools/build_game.py, tools/build_ds2.py]
tags: [art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Region-tinted and cycling sprite palettes

## Goal
Sprites take their region palette for those ranges.

Result (2026-12-03): every placed sprite's BAM is written with its region's whole palette (DS draws a region with one VGA palette; regions differ at 80-127 and 224-239), PCs, script-created creatures and spell effects with GPLDATA PAL 1 instead of the UI palette PAL 1000. No object is placed in two regions with different palettes (the build would print a count). Checked: Notaku's BAM (D1RG07) and the mirrors' (D1RG0D) match their region palettes at all 64 tinted entries; scenarios `sprite_palette_rg07` and `sprite_palette_rg0d` take the shots. Cycling (240-252) stays still: [sprite-palette-cycling](/tasks/sprite-palette-cycling.md). Comparing with the original game needs the user's captures: [sprite-palettes-ds-capture](/tasks/sprite-palettes-ds-capture.md).

## Done when
Screenshots match DS colours in two regions.

## Depends on
- Nothing: this task can start now.
