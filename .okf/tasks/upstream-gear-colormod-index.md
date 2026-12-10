---
type: task
title: 'Upstream: gear colour modifications (opcode 8/9 on 0x1_-0x3_) tint the wrong palette'
description: 'Actor::SetColorMod stores a location 0xL_ mod at ColorMods[8*L + role] (L = 0 body, 1 weapon, 2 offhand, 3 helmet), but CharAnimations reads ColorMods[8 * PaletteType], and CheckColorMod marks change[location >> 3]: a weapon glow lands on MAIN_2 and the WEAPON palette reads block 5. Same PaletteType-vs-byte mixup as upstream-gear-palette-shift.'
status: draft
task_state: open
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

## Result (2026-12-04)
- Commit `9fe6c4f11` on `pr-gear-colormod-index` (GemRB worktree `D:\Downloads\gemrb\gemrb-wt\pr-gear-colormod-index`, SSH-signed), **stacked on `pr-gear-palette-shift`** (4dd45a75c, which is not pushed yet): the new helper replaces that commit's inline mapping, and the test goes in the same new `Test_CharAnimations.cpp`. Build `gemrb-build\pr-gear-colormod-index[-install]`.
- Fix: `static unsigned int ColorLocation(PaletteType)` in `CharAnimations.cpp` (0 for MAIN..MAIN_5, 1/2/3 for WEAPON/OFFHAND/HELMET), used for the colour stat byte (`SetupColors`), the modification block (`SetupColors` needMod check, `SetupRGBModification`) and `CheckColorMod` / `PulseRGBModifiers` (`static MarkLocationChanged` flags every palette type of location `i >> 3`). `ColorMods` keeps its 64 entries (only 0-31 are written).
- Test: `CharAnimationsTest.GearColorModsChangeTheirOwnPart` (demo CHMB1, tint at `ColorMods[8]` = location 0x10): only `ModPartPalettes[WEAPON]` is set, and after `CheckColorMod` only `change[WEAPON]`; `GearColorModPulseUpdatesItsOwnPart` (a weapon pulse that ends drops `ModPartPalettes[WEAPON]`). Each fails with its part of the fix reverted (checked). Suite: 283 passed, 2 known VFS failures.
- `upstream_check.py lint` 0 findings; clang-format 17 clean on the changed lines (removed the blank line before the namespace's closing brace in the test file, which clang-format flagged next to the new test).
- Texts: `D:\Downloads\gemrb\pr-text\issue-gear-colormod-index.md`, `pr-gear-colormod-index.md`. Submit: [upstream-gear-colormod-index-submit](/tasks/upstream-gear-colormod-index-submit.md) (opens after the gear-palette-shift PR).
- `/code-review medium` on the commit: 1 important (`PulseRGBModifiers` still flagged `change[i >> 3]`: fixed, with the pulse test), 1 nit taken (pulse test), 1 nit skipped (`ColorMods` sized 64 where 32 are used: no behaviour change, kept the diff small), 1 pre-existing filed as [upstream-colormod-constant-refresh](/tasks/upstream-colormod-constant-refresh.md) (proposed).

Reopened (user, 2026-12-05): not pushed until the bug and the fix are verified for real, per "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). Check the evidence above against it: reproduce on a stock setup through the shipped code path with the real trigger, show the fix on that same path (before and after), record both here, rebase onto current upstream/master and rerun `tools/upstream_check.py lint`. If it cannot be verified, set `needs-user` asking for what is missing, or close it. Known gap: Only a live unit test, not checked in a real game; show the tint landing on the wrong and then the right part in a running game.

## Rebased (2026-12-10)
Rebased onto upstream/master `56871aa4a` (no conflicts; the 5 new upstream commits touch no CharAnimations file): commit now `ce1d9b8b5` (signed). `upstream_check.py lint` 0 findings; `gemrb_build.py --only test`: 286 passed, 0 failures, both `GearColorMod*` tests OK. Build dir reconfigured to `dsport\tools\gemrb_live_tests.cmake` (it pointed at a deleted worktree). Still open: the in-game before/after asked for above. The submit script `D:\Downloads\gemrb\pr-text\submit-2026-12-10.ps1` skips it unless run with `-IncludeGearColormod`.
