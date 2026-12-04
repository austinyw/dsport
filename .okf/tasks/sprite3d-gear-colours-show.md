---
type: task
title: 'Rendered sprites: make the gear colours show on the shipped GemRB'
description: 'The gear colour effects are in the items, but GemRB 0.9.5 gives gear parts gradient 0 or 1 only (upstream-gear-palette-shift); pick a way to show metal and leather gear until a fixed GemRB ships, then check the sprite3d_gear shots.'
status: draft
task_state: open
priority: 6
size: S
depends_on: [/tasks/sprite3d-gear-colours.md]
touches: [tools/items.py]
tags: [art, sprites, items, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# Rendered sprites: make the gear colours show on the shipped GemRB

Follow-up of [gear colours](/tasks/sprite3d-gear-colours.md); engine cause: [upstream-gear-palette-shift](/tasks/upstream-gear-palette-shift.md).

## Goal
In the `sprite3d_gear` shots the sword, axe and helmet read as metal and the shield as wood/leather.

## Facts
- `items.py` gives every item with an `ANIM_CODE` opcode 7 equip effects in BG's layout (`gear_colours()`: metal role = steel 1 / bone 3 / wood 4, leather role = wood 4, on part 0x1_/0x2_/0x3_). The stats are right (sword: `IE_METAL_COLOR` 0x02020102), but GemRB 0.9.5 reads `Colors[i] >> 31` for every gear part, so gear is always pal16 row 0 (pale skin) unless bit 31 is set (then row 1, grey steel).
- Options: (a) wait for the upstream fix and a GemRB build with it; (b) workaround on 0.9.5: an extra opcode 7 on the helmet byte with bit 7 set (p2 0x30|role, p1 0x80|grad) makes all gear parts row 1 (steel) for that role, but no brown leather, and a fixed GemRB would then read gradient 0x80+ for the helmet; (c) make pal16 row 1 or a row reachable as 0/1 suit gear (row 0 is skin for PCs: no). Pick one; (b) is a hack that must go when the fix ships.

## Done when
The gear_* shots read as metal/wood/leather (copy them to `work/review/sprite3d-gear-colours/`), and `harness.py --all` passes.
