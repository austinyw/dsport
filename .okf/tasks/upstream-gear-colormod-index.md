---
type: task
title: 'Upstream: gear colour modifications (opcode 8/9 on 0x1_-0x3_) tint the wrong palette'
description: 'Actor::SetColorMod stores a location 0xL_ mod at ColorMods[8*L + role] (L = 0 body, 1 weapon, 2 offhand, 3 helmet), but CharAnimations reads ColorMods[8 * PaletteType], and CheckColorMod marks change[location >> 3]: a weapon glow lands on MAIN_2 and the WEAPON palette reads block 5. Same PaletteType-vs-byte mixup as upstream-gear-palette-shift.'
status: draft
task_state: proposed
parent: upstream-gear-palette-shift
priority: 7
size: S
depends_on: [/tasks/upstream-gear-palette-shift.md]
touches: []
tags: [upstream, gemrb, art, sprites, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---
# Upstream: gear colour modifications (opcode 8/9 on 0x1_-0x3_) tint the wrong palette

## Goal
A colour modification on a gear location (opcode 8 glow / 9 lighten / 51-52 tint with location high nibble 1, 2 or 3) changes the weapon, offhand or helmet part, not a body palette.

## Context
- Found in [upstream-gear-palette-shift](/tasks/upstream-gear-palette-shift.md) (2026-12-04, master 722720dd5). `Actor::SetColorMod` maps location `00xx0yyy` to `000xxyyy`: weapon mods land at `ColorMods[8..15]`, offhand `[16..23]`, helmet `[24..31]`.
- `CharAnimations::SetupColors(type)` checks `ColorMods[i + 8 * UnderType(type)]` and `SetupRGBModification` uses `mods + 8 * UnderType(type)`: WEAPON (5) reads `[40..47]`, which nothing writes, and MAIN_2 (1) reads the weapon's block. `CheckColorMod` sets `change[location >> 3]`, so an expired weapon mod refreshes MAIN_2.
- Since `39f65ddd7` (2013, MAIN_2..MAIN_5 inserted before WEAPON). The mods for MAIN_2..MAIN_5 probably should share block 0 (body).
- Fix the same way as the gradient fix (a PaletteType -> colour byte mapping, maybe one helper used by both), with a live unit test like `Test_CharAnimations.cpp`. Separate PR: different opcodes, different code.

## Done when
A fix with a unit test, ready for an upstream issue + PR (split into a needs-user `-submit` task as usual).
