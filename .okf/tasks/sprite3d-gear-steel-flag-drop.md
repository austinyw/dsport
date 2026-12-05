---
type: task
title: 'Rendered sprites: drop the 0.9.5 gear steel flag once GemRB ships the palette fix'
description: 'items.py STEEL_FLAG (opcode 7, helmet byte 0x80|STEEL) makes gear metal steel on GemRB 0.9.5; on a GemRB with the upstream gear-palette fix it turns helmets pale (row 0x81 is out of range), so remove it when that GemRB is released.'
status: draft
task_state: proposed
priority: 7
size: S
parent: sprite3d-gear-colours-show
depends_on: [/tasks/upstream-gear-palette-shift-submit.md]
touches: [tools/items.py]
tags: [art, sprites, items]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# Rendered sprites: drop the 0.9.5 gear steel flag once GemRB ships the palette fix

Follow-up of [gear colours show](/tasks/sprite3d-gear-colours-show.md).

## Goal
When a released GemRB reads gear colours from byte 1/2/3 ([upstream-gear-palette-shift](/tasks/upstream-gear-palette-shift.md)), the port uses the real per-part rows (steel, bone, wood, brown leather) and no longer writes the bit-31 workaround.

## Facts
- `tools/items.py` `gear_colours()` adds `effect(7, STEEL_FLAG | STEEL, 0x30)` to steel items (and uses it in place of a steel helmet's metal effect). On the fixed engine the helmet byte then reads row 0x81, which `GetPalette16` maps to row 0 (pale).
- Alternative if 0.9.5 must stay supported too: keep the flag and give the port's own `pal16` rows 128+k = row k (the port copies the demo's 12x88 `pal16.png` into its override), so the fixed engine reads row 0x81 as row 1.

## Done when
The flag is gone (or pal16 mirrored), the `sprite3d_gear` shots on the new GemRB show steel weapons/helmet and a brown shield, and `harness.py --all` passes.
