---
type: task
title: 'Rendered sprites: gear colours (item colour effects for the overlay parts)'
description: 'Give weapons, shields and helmets equip effects that set the colour of their overlay part, so the rendered gear is metal and leather, not the pale default gradient.'
status: draft
task_state: done
priority: 6
size: M
depends_on: [/tasks/sprite3d-equipment-overlays.md]
touches: [tools/items.py]
verify_none: 'the colours cannot show on GemRB 0.9.5 (upstream-gear-palette-shift); pilot sprite3d_gear (not in --all, needs rendered BAMs) shows the effects set the stats, sprite3d-gear-colours-show verifies the look'
tags: [art, sprites, items, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T19:00:00Z
---

# Rendered sprites: gear colours (item colour effects for the overlay parts)

Follow-up of [equipment overlays](/tasks/sprite3d-equipment-overlays.md); part of [Phase 6: new art](/tasks/phase-6-art.md).

## Goal
The sword and axe overlays look like metal, the shield like wood/leather, the helmet like metal, in game.

## Facts
- With avatars.2da `PALETTE` 0, GemRB rebuilds each part's palette with `SetupPaperdollColours(Colors, type)`: the weapon, offhand and helmet parts take byte 1, 2 and 3 of each colour stat (`Colors[i] >> 8 * type`). A PC's colour stats have only byte 0 set, so every gear role gets gradient 0: in the `sprite3d_gear` shots (2026-12-03, `work/review/sprite3d-equipment-overlays/`) the sword, axe, shield and helmet are skin-pale.
- BG's native way: the item's equip effects use opcode 7 (Set character colour) with param2 = location, whose high nibble is the part (0x1_ weapon, 0x2_ shield/offhand, 0x3_ helmet) and low nibble the role (0 metal, 1 minor, 2 major, 3 skin, 4 leather, 5 armor, 6 hair). Check the exact location coding in `fx_set_color_gradient` (`gemrb/plugins/FXOpcodes`) of the shipped GemRB first.

## Steps
1. Read the opcode 7 handler; pick gradients (pal16 rows) for steel, bone/obsidian (DS weapons are often non-metal), wood and leather.
2. `tools/items.py`: add the colour effects to the equip effects of every item with an `ANIM_CODE` (by type, maybe by material from the DS name: bone, obsidian, wood, steel).
3. Rerun `tests/scenarios/pilot/sprite3d_gear.json` (needs the rendered BAMs: see its "about"); shots.

## Done when
The gear overlays in the `sprite3d_gear` shots read as metal/wood/leather, and `harness.py --all` passes.

## Outcome (2026-12-04)
- Opcode 7 (0.9.5 `fx_set_color_gradient` -> `Actor::SetColor(p2, p1)`): p2 low nibble = role (0-6), high nibble = byte of the colour stat (1 weapon, 2 offhand, 3 helmet, 15 all); `HackColorEffects` moves a weapon in the shield slot from 0x1_ to 0x2_. Shipped pal16 = demo `override/pal16.png` (12 x 88); only rows 0-7 are natural ramps: 0 pale skin, 1 grey steel, 2 olive, 3 tan bone, 4 dark brown, 5 teal, 6 blue, 7 green.
- `tools/items.py` `gear_colours()`: every item with an `ANIM_CODE` gets two equip effects opcode 7: metal role (part|0) = steel 1 (bone 3 / wood 4 by name fragment), leather role (part|4) = wood 4. The rendered gear uses only metal (sword, axe, helmet) and leather (shield). In the build, DI01012 has (7, p1 1, p2 0x10) and (7, p1 4, p2 0x14), and in game `IE_METAL_COLOR` = 0x02020102.
- **The colours do not show on GemRB 0.9.5**: `SetupColors` passes the `PaletteType` value (WEAPON 5, OFFHAND 6, HELMET 7) to `SetupPaperdollColours`, whose shift `8 * type` clamps to 31, so every gear part reads only bit 31 of each stat: gear is always pal16 row 0. The `sprite3d_gear` shots (2026-12-04) show the gear pixels on row 0 (e.g. 224,188,184). Filed [upstream-gear-palette-shift](/tasks/upstream-gear-palette-shift.md) (engine fix) and [sprite3d-gear-colours-show](/tasks/sprite3d-gear-colours-show.md) (make it show: wait for the fix or a 0.9.5 workaround).
- `harness.py --all` (busy machine) had 6 failures; the serial rerun passed all but `place_effect`, which fails on a preset global unrelated to items: filed [place-effect-tl32-preset](/tasks/place-effect-tl32-preset.md).
