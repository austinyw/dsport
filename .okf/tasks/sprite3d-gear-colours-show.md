---
type: task
title: 'Rendered sprites: make the gear colours show on the shipped GemRB'
description: 'The gear colour effects are in the items, but GemRB 0.9.5 gives gear parts gradient 0 or 1 only (upstream-gear-palette-shift); pick a way to show metal and leather gear until a fixed GemRB ships, then check the sprite3d_gear shots.'
status: draft
task_state: in-progress
priority: 6
size: S
depends_on: [/tasks/sprite3d-gear-colours.md]
touches: [tools/items.py]
tags: [art, sprites, items, claude-only]
verify_none: the proving scenario pilot/sprite3d_gear needs the rendered BAMs and is not in --all; run by hand (PASS 5/5, shots in work/review/sprite3d-gear-colours/)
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

## Result (2026-12-04)
- Picked (b). `items.py` `gear_colours()`: a steel item (metal row `STEEL`) gets one more opcode 7 effect, p2 `0x30` (helmet byte, metal role), p1 `0x80|STEEL` (`STEEL_FLAG`); a steel helmet gets it in place of its plain metal effect. On 0.9.5 this sets bit 31 of `IE_METAL_COLOR`, so every gear part's metal role reads pal16 row 1 (grey steel). Bone/wood items (metal row 3/4) get no flag and stay row 0 (pale, close to bone or light wood).
- Not reachable on 0.9.5: brown leather/wood. Each gear role reads row 0 or 1 only, and the colour-modifier route (opcode 8 tint) is broken the same way (`ColorMods[i + 8*type]` vs `SetColorMod`'s index, [upstream-gear-colormod-index](/tasks/upstream-gear-colormod-index.md)). The shield's leather role stays row 0. Rows 0/1 of pal16 are not changed (row 0 is every unset colour stat).
- On a GemRB with the upstream fix, the helmet byte reads row 0x81: out of range, so `GetPalette16` gives row 0 (helmet pale). The flag must go when that GemRB is released: [sprite3d-gear-steel-flag-drop](/tasks/sprite3d-gear-steel-flag-drop.md) (proposed).
- Check: `sprite3d_gear` PASS 5/5 with the BAMs of the sprite3d-gear-models worktree (copied into `build/sprite3d/bam`, `sprite3d.py install`). Shots in `work/review/sprite3d-gear-colours/` (`gear_sheet.png`, `gear_zoom.png` crops): sword blade, axe head and helmet grey steel; axe haft, sword grip and shield pale (row 0), reading as light wood/leather, not brown.
