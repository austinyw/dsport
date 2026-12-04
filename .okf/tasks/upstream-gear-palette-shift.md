---
type: task
title: 'Upstream: weapon, offhand and helmet parts always get colour gradient 0'
description: 'CharAnimations::SetupColors passes the PaletteType value (WEAPON 5, OFFHAND 6, HELMET 7) to SetupPaperdollColours, which shifts each colour stat by 8*type clamped to 31, so gear parts read only bit 31 instead of byte 1/2/3 and item colour effects (opcode 7, 0x1_/0x2_/0x3_) never show; fix and file upstream.'
status: draft
task_state: open
priority: 6
size: S
depends_on: []
touches: []
tags: [upstream, gemrb, art, sprites]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# Upstream: weapon, offhand and helmet parts always get colour gradient 0

## Goal
Gear overlays of a recoloured animation (avatars.2da `PALETTE` 0) take their colours from byte 1 (weapon), 2 (offhand) and 3 (helmet) of the colour stats, as opcode 7 (`fx_set_color_gradient`, location high nibble 1/2/3) writes them.

## Context
- Found in [sprite3d-gear-colours](/tasks/sprite3d-gear-colours.md) (2026-12-04). `CharAnimations::SetupColors(type)` calls `SetupPaperdollColours(Colors, type)` (0.9.5 `core/CharAnimations.cpp:567`; master `UnderType(type)`, line 551). The enum is `MAIN, MAIN_2..MAIN_5, WEAPON, OFFHAND, HELMET` (`CharAnimations.h:104`), so WEAPON = 5, and `SetupPaperdollColours` does `s = Clamp(8 * type, 0, 31)`; `colors[idx] >> 31` is 0 or 1. The byte layout (`Actor::SetColor`: high nibble 1 weapon, 2 offhand, 3 helmet) expects shift 8, 16, 24. Probably broke when `MAIN_2..MAIN_5` were inserted before `WEAPON`.
- Repro in the port: `tests/scenarios/pilot/sprite3d_gear.json` (needs the rendered BAMs). DI01012's equip effects set `IE_METAL_COLOR` to 0x02020102 (byte 1 = steel row 1), yet the sword's pixels are pal16 row 0 (pale skin).
- Likely fix: for `type >= WEAPON` pass `UnderType(type) - UnderType(WEAPON) + 1`; check the other caller (`SetupPaperdollColours(colors, type)` at 0.9.5 line 3042, the paperdoll/inventory path) for the same mapping.
- Upstream workflow: [GemRB upstream MRs](/reference/gemrb-upstream-mrs.md); an engine-fix scenario goes in `tests/scenarios/upstream/`.

## Done when
A fix with a GemRB test or minimal reproduction, ready for an upstream issue + PR (split into a needs-user `-submit` task as usual).
