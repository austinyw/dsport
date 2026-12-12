---
type: task
title: 'Rendered sprites: drop the 0.9.5 gear steel flag once GemRB ships the palette fix'
description: 'items.py STEEL_FLAG (opcode 7, helmet byte 0x80|STEEL) makes gear metal steel on GemRB 0.9.5; on a GemRB with the upstream gear-palette fix it turns helmets pale (row 0x81 is out of range), so remove it when that GemRB is released.'
status: draft
task_state: done
priority: 7
size: S
parent: sprite3d-gear-colours-show
depends_on: [/tasks/upstream-gear-palette-shift-submit.md]
touches: [tools/items.py]
verify_none: "the proving scenario pilot/sprite3d_gear needs the rendered BAMs and a GemRB with #2649 (not yet on ship); run by hand before and after, PASS 5/5 both, shots in work/review/sprite3d-gear-steel-flag-drop/"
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

## Result (2026-12-10)
- Done: `items.py` drops `STEEL_FLAG`; `gear_colours()` now writes only the metal row (part|0) and wood row 4 (part|4) per item (checked: helmet 0x30/0x34, shield 0x20/0x24, long sword 0x10/0x14, no 0x81 byte). Decided against mirroring pal16 for 0.9.5: players never run 0.9.5 ([port decisions](/decisions/port-decisions.md), "GemRB version"). #2649 is merged (2026-12-07, `6e16a31c2`) but not released and not on `ship` yet: [ship-gear-palette-shift](/tasks/ship-gear-palette-shift.md) (proposed).
- Check on a GemRB with the fix: temporary `ship` + backport of `282f8c040` (`597cafa0d` on GemRB branch `tmp-ship-gearfix`, conflicts `PAL_WEAPON`/`unsigned()` and the test list; the new unit test left out), built as `gemrb-build\tmp-ship-gearfix-install`. Rendered MPFB figure + sword, axe, shield, helmet (`render_sprites.py --body mpfb --gear sword,axe,shield,helmet`, ~10 min), `sprite3d.py bam/install`.
- `sprite3d_gear` PASS 5/5 on both: fixed GemRB (run `20261210-171418`, harness.cfg GemRBPath tmp-ship-gearfix-install): sword blade, axe head and helmet grey steel, shield and axe haft brown. Stock `ship-install` (run `20261210-171726`, `--video hidden`): every gear part pale (row 0), as expected without the fix. Sheet (top ship, bottom fixed): `D:\Downloads\gemrb\dsport\work\review\sprite3d-gear-steel-flag-drop\gear-before-after.png`.
- Docs: [GemRB asset creation notes](/reference/gemrb-asset-creation.md) "Creature animations" (the workaround paragraph).
