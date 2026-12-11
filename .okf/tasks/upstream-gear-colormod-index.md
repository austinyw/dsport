---
type: task
title: 'Upstream: gear colour modifications (opcode 8/9 on 0x1_-0x3_) tint the wrong palette'
description: 'Actor::SetColorMod stores a location 0xL_ mod at ColorMods[8*L + role] (L = 0 body, 1 weapon, 2 offhand, 3 helmet), but CharAnimations reads ColorMods[8 * PaletteType], and CheckColorMod marks change[location >> 3]: a weapon glow lands on MAIN_2 and the WEAPON palette reads block 5. Same PaletteType-vs-byte mixup as upstream-gear-palette-shift.'
status: draft
task_state: done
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

## Verified for real (2026-12-10)
- Real trigger found by scanning stock BG:EE ITM/SPL (KEY + BIFF V1, `build/scan_itm.py`, untracked): the mace `BLUN11` has opcode 8 glow pulses as equip effects on locations 0x10 (`p1` 0x20456f00), 0x14 and 0x15 (0x002a5100). Other stock items with gear-location op 8/9: BLAKBLAD, FBLADE, MORSWORD, PHANBLAD, HAMM03, PLAT98 (armour with weapon/offhand/helmet glows), GHOST.
- Driven by the new `tools/bgee_colormod_check.py` (reuses `gemrb_gear_colour_bgee_test.py`: stock BG:EE, only read; new game, Khalid with `BLUN11` created and equipped in slot 11, no other effect applied; two shots 0.7 s apart). Log: `slots ... 11:BLUN11 ... equipped weapon 11`.
- Before = `56871aa4a` (upstream/master, the commit's parent, built in the same build dir), after = `ce1d9b8b5`; both `gemrb_build.py` exit 0, then the build dir was rebuilt at `ce1d9b8b5` again.
  - Before: the mace is plain gold in both shots; after: the mace head and shaft glow orange (pulse). `build/gearbgee/cmp.png` (copied to `D:\Downloads\gemrb\pr-text\gear-colormod-index-bgee.png`): before shot1, shot2, after shot1, shot2, actor zoomed 4x.
  - Pixel diff before vs after shot1 (threshold 24): 253 px, all in bbox (382,252)-(418,306) = the weapon hand; 0 px elsewhere on screen. Mean RGB of those px (117,99,86) before -> (133,111,88) after.
- `upstream_check.py lint` after: 0 finding(s). Issue steps now use BG:EE + BLUN11; the PR "Tested" paragraph names the in-game check. The submit script still needs `-IncludeGearColormod` (the `-submit` task's call).

Result (2026-12-10): bug and fix shown in stock BG:EE with the stock BLUN11 mace's own equip effects (plain gold on master, orange pulse with the fix); ready for the -submit task.

verify_none: upstream GemRB engine fix; proven by the GemRB unit tests and the stock BG:EE before/after run (tools/bgee_colormod_check.py), no port scenario changes

## In-game test, started (2026-12-10)
Tool `pr-text\gear-colormod-index\colormod_all_games.py`. The first BG2 probe failed for setup reasons (opening cutscene; `GetSlots` flag -1 returns empty slots). PST can't show the bug (no gear parts). Second pass the same day (`colormod_items.py`: the games' own glowing items, avatar 0x6100 as chargen sets it): BG1 and BG2 show the bug and the fix (BLUN11 mace glows only with the fix; the GHOST ring lightens the shield only with the fix; plain-gear controls unchanged). IWD (late chapter-text pause, actor off view or not drawn) and IWD2 (DAGG05 looks the same on both builds) are not shown yet. What's left: `D:\Downloads\gemrb\pr-text\test-plan-2026-12-10.md`, section "Colormod".

## In-game test, all four classic games (2026-12-10, evening)
Shown on BG1, BG2, IWD and IWD2 (details: test plan, "Colormod, third pass"). Changed px around the actor, closest frames of 8-shot bursts, master vs `ce1d9b8b5`: plain-gear controls 0 in all four; weapon BG1 `BLUN11` 52, BG2 `BLUN11` 31, IWD `DAGG04` 58, IWD2 `00SWDL97` 35 on the blade (+25 candle flicker); ring `GHOST` 42/29/52 on the shield or sword hand. Why the gaps were open: IWD has only one `CHMF1` file, so avatar 0x6100 drew nothing (0x6200 works); `MoveToArea` kept off-map coordinates; IWD2's `00DAGG05` glow is a dark pulse; idle-animation frames, not only walkers, made the controls noisy. PR and issue texts (working and send-ready copies) carry the results; PR picture `pr-text\gear-colormod-index\gear-colormod-all-games.png`, attached by hand through the submit script's `prImages` step.
