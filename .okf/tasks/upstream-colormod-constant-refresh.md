---
type: task
title: 'Upstream: check that constant colour modifications (speed -1) refresh the palette'
description: 'Actor::SetColorMod writes CharAnimations::ColorMods but never sets change[], and PulseRGBModifiers only flags parts for speed > 0, so a constant tint (opcodes 8, 51, 52) may only show at the next SetColors. Unverified review finding.'
status: draft
task_state: rejected
rejected_reason: 'Not related to the port and not critical (user, 2026-12-06; user-answers-2026-12-06c)'
parent: upstream-gear-colormod-index
priority: 8
size: S
depends_on: [/tasks/upstream-gear-colormod-index.md]
touches: []
tags: [upstream, gemrb, art, sprites, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---
# Upstream: check that constant colour modifications (speed -1) refresh the palette

## Goal
Know whether a constant colour modification shows at once, and fix it upstream if it does not.

## Context
- From `/code-review medium` on `pr-gear-colormod-index` (2026-12-04, pre-existing, not verified): `Actor::SetColorMod` (master `Actor.cpp` ~8120) sets `ColorMods[location]` / `GlobalColorMod` without touching `anims->change`, and `CharAnimations::PulseRGBModifiers` flags a part only for `speed > 0`. `SetupColors` (which builds `ModPartPalettes`) runs from `SetColors` (actor init, `UnlockPalette`, the colour stat handler at `Actor.cpp` ~1492) or a `change` flag.
- Unknown: whether effect re-application (`RefreshEffects` -> opcode 7 / colour stats) already calls `SetColors` every tick, which would hide the issue. Check that first (a debugger breakpoint or a live test with an actor and an opcode 52 effect).
- If real: in `SetColorMod`, mark the palettes of the location (`MarkLocationChanged` from the gear-colormod fix) or all of them for 0xff.

## Done when
Either a note that it is not a bug (with the call path that refreshes it), or a fix with a live test ready for an upstream issue + PR.
