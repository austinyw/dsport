---
type: task
title: 'Check why a GUIScript opcode 7 on the gear bytes did not change the BG:EE gear colours'
description: 'In the BG:EE gear colour check, GemRB.ApplyEffect(1, "Color:SetPalette", 13, 0x10..0x36) set the gear bytes to 0x0d (stats confirm) yet the sword, shield and helmet looked the same as before it, with the gear fix applied; find out whether gradient 13 just looks alike or the palette is not rebuilt.'
status: draft
task_state: proposed
parent: upstream-gear-palette-shift
priority: 7
size: S
depends_on: []
touches: []
tags: [upstream, gemrb, sprites, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Check why a GUIScript opcode 7 on the gear bytes did not change the BG:EE gear colours

## Context
- `tools/gemrb_gear_colour_bgee_test.py <install> <name> [<BG:EE dir> [<gradient>]]` takes shot2 after `ApplyEffect` of opcode 7 on locations 0x10-0x16, 0x20-0x26, 0x30-0x36. With the fix from [upstream-gear-palette-shift](/tasks/upstream-gear-palette-shift.md) the stats read `0d0d0d1b ...`, but shot2 looks like shot1 (steel gear).
- Either gradient 13 resembles the items' gradients, or the part palettes are not rebuilt when the colour stats change after the first draw (a second GemRB bug).

## Done when
A rerun with a gradient far from steel (try several) shows whether the gear colours follow; if they do not, a minimal repro and a proposed upstream task.
