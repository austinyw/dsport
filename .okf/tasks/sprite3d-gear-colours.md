---
type: task
title: 'Rendered sprites: gear colours (item colour effects for the overlay parts)'
description: 'Give weapons, shields and helmets equip effects that set the colour of their overlay part, so the rendered gear is metal and leather, not the pale default gradient.'
status: draft
task_state: open
priority: 6
size: M
depends_on: [/tasks/sprite3d-equipment-overlays.md]
touches: [tools/items.py]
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
