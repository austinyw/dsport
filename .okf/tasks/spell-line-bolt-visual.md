---
type: task
title: 'Draw the Lightning Bolt box'
description: 'Since spell-area-line-centred the Lightning Bolt PRO is a GemRB wall (PEF_WALL) with no visual: only the per-target hit effect shows. Give it a bolt along its box as DS1 draws it.'
status: draft
task_state: proposed
priority: 9
size: S
parent: spell-area-line-centred
depends_on: []
touches: [tools/spells.py]
tags: [creatures, spells]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Draw the Lightning Bolt box

## Goal
A Lightning Bolt shows a bolt over its 480 x 120 px box, as DS1 draws it.

## Context
- [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "DS area and range units" (line).
- The old `PEF_LINE` PRO drew the `DSBOLT` spark BAM along its path; the wall (`PEF_WALL`, speed 0) has none. GemRB walls play `Extension->VVCRes` (PRO 0x21c) at the centre for the wall's duration (`Projectile.cpp`, `SetDefaultDuration(duration - GameTime)`, about 0-5 ticks here), so a VVC there may need a longer wall (Delay x count) or its own duration.
- First trace how DS1 draws the bolt (the AoE template's FX object, `spell-hit-effects-ds1` notes in the concept).

## Done when
A screenshot of `spell_area_line_cone` (`after_bolt`) shows the bolt, and the scenario still passes.
