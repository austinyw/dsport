---
type: task
title: 'Upstream: weapon, offhand and helmet parts always get colour gradient 0'
description: 'CharAnimations::SetupColors passes the PaletteType value (WEAPON 5, OFFHAND 6, HELMET 7) to SetupPaperdollColours, which shifts each colour stat by 8*type clamped to 31, so gear parts read only bit 31 instead of byte 1/2/3 and item colour effects (opcode 7, 0x1_/0x2_/0x3_) never show; fix and file upstream.'
status: draft
task_state: done
priority: 6
size: S
depends_on: []
touches: []
verify_none: upstream GemRB engine fix; proven by the GemRB unit test and the stock BG:EE before/after run (tools/gemrb_gear_colour_bgee_test.py), no port scenario changes
tags: [upstream, gemrb, art, sprites, claude-only]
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

## Result (2026-12-04)
- Commit `4dd45a75c` on `pr-gear-palette-shift` (GemRB worktree `D:\Downloads\gemrb\gemrb-wt\pr-gear-palette-shift`, on upstream/master 722720dd5, SSH-signed), build `gemrb-build\pr-gear-palette-shift[-install]`. `SetupColors` maps WEAPON/OFFHAND/HELMET to byte 1/2/3 and every body palette (MAIN..MAIN_5) to byte 0. The paperdoll caller (`GetPaperdollImage` via `Button_SetPLT`) already passes 1/2 from `PaperDoll.py`: unchanged.
- History: `39f65ddd7` (2013) put MAIN_2..MAIN_5 before WEAPON, making the shift 40-56; x86 masked it back to 8/16/24, so it worked by accident until `f4d39ad84` (2018, "fix slew of undefined behavior") clamped the shift to 31.
- Test: new live test `gemrb/tests/core/Test_CharAnimations.cpp` (demo CHMB1, colour stats 0x04030201; demo pal16 rows 0-4 differ). Passes with the fix (281 passed, 2 known VFS failures); with the one line reverted it fails on the weapon, offhand and helmet palettes. `upstream_check.py lint` 0 findings; clang-format 17 clean on the changed lines.
- No in-game check: the demo has no gear overlays, no IE game is on this PC, and the port's rendered gear BAMs are not built (15 min Blender render); [sprite3d-gear-colours-show](/tasks/sprite3d-gear-colours-show.md) checks the look in the port.
- Texts: `D:\Downloads\gemrb\pr-text\issue-gear-palette-shift.md`, `pr-gear-palette-shift.md`. Submit: [upstream-gear-palette-shift-submit](/tasks/upstream-gear-palette-shift-submit.md).
- `/code-review medium` on the branch: 1 pre-existing (the ColorMods mixup below), 2 nits; took the MAIN_2 one (test now checks MAIN_2 reads byte 0, commit body says MAIN_2..MAIN_5 read the gear bytes before), skipped asserting the demo row's palette type in the test.
- Same mixup in the colour modifications (ColorMods block per PaletteType vs per location): [upstream-gear-colormod-index](/tasks/upstream-gear-colormod-index.md) (proposed).

Reopened (user, 2026-12-05): not pushed until the bug and the fix are verified for real, per "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). Check the evidence above against it: reproduce on a stock setup through the shipped code path with the real trigger, show the fix on that same path (before and after), record both here, rebase onto current upstream/master and rerun `tools/upstream_check.py lint`. If it cannot be verified, set `needs-user` asking for what is missing, or close it. Known gap: Only a unit test, no in-game check; show the wrong and fixed gear colours in a running game with gear overlays.

## Verified for real (2026-12-05)
- Rebased onto upstream/master e4bb74900: `d8e700aa6` on `pr-gear-palette-shift` (SSH-signed, `G`). `tools/upstream_check.py lint` 0 findings; `gemrb_build.py ... --only test` 281 passed, 2 known VFS failures, 0 new.
- Stock BG:EE (`C:\Steam\...\Baldur's Gate Enhanced Edition`, only read) through the shipped path, driven by `tools/gemrb_gear_colour_bgee_test.py` (template `gemrb_nto_bgee_test.py`): new game, Khalid (0x6xxx avatar, `PALETTE` 0) with stock `SW1H01`, `SHLD05`, `HELM01` put in his equipment slots. The items' own opcode 7 equip effects set the gear bytes: `IE_METAL_COLOR` 0x0ed7631b, colour stats `0ed7631b ca181818 1c420808 0c0c0c0c ca5e5e5e ca64f81b 04040404`.
  - Before (same build dir at upstream/master e4bb74900): sword, shield and helmet drawn brown/gold (gradient 0/1).
  - After (`d8e700aa6`): steel helmet, steel sword, darker shield; body unchanged.
  - Image: `D:\Downloads\gemrb\pr-text\gear-palette-shift-bgee.png` (left master, right fix), for the issue. Run output in the worktree's `build/gearbgee/{before-keep,after}/`.
  - The script's second shot (extra opcode 7 gradient 13 via `GemRB.ApplyEffect` on 0x10-0x36) showed no visible change after the fix either; not used as evidence (stock item effects are the real trigger).
- Issue and PR texts updated: steps to reproduce on BG:EE, PR "Tested" paragraph names the in-game check. The `-submit` task stays the push step.

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: eipt-ds1.json): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all` in the worktree (after its build), commit, then finish again ds2: no suite receipt (D:\Downloads\gemrb\dsport\.claude\worktrees\upstream-gear-palette-shift\build\receipt-ds2.json): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all --ds2` in the worktree (after its build), commit, then finish again task upstream-gear-palette-shift has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - I produced each of these myself: before and after BG:EE screenshots (gold → steel gear in `build/gearbgee/vfy-cmp.png`), `d8e700aa6` signed (`G`) on upstream/master e4bb74900, lint "0 finding(s)", and `--only test` "281 passed, 2 known failures, 0 new" with CharAnimationsTest OK.
- check-scenarios: n/a - `git diff main...HEAD --stat` shows no files under tests/scenarios/; the in-game check is the standalone tool `tools/gemrb_gear_colour_bgee_test.py`, which uses the stock items' own equip effects.
- check-loosened: n/a - The branch does not change anything under tests/.
- check-todo-delta: n/a - This is an upstream GemRB engine fix, not a translator task.
- check-followups: pass - The new `upstream-gear-recolour-refresh.md` looks into why a GUIScript-applied opcode 7 showed no visible change, which is separate from this task's "Done when" (a fix with a test, ready for issue and PR).

### Fix for verifier fail 1 (2026-12-06)
- The branch now differs from main only in this task file (the BG:EE tool and `verify_none` were merged in earlier commits), so `receipt.check('main', 'HEAD', ...)` returns no problems: "no suite receipt needed: the branch changes no build input, test or run tool".
- Suites run anyway on 76bc0c3d after `build_game.py` and `build_ds2.py` (both exit 0): DS1 137/137 passed; DS2 19/21, failures `ds2_death_give` and `ds2_journal_end` ("no done event" on the D2RG44 trip, the known pitfall, with 14 GemRB instances running; [ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md)); `ds2_faction_staged` passed on rerun. Nothing in this task touches the game.

## Submitted (2026-12-07)
Submitted by the user 2026-12-07 after a rebase onto `26e6e4401` (`282f8c040`, CMakeLists test-list conflict with #2630 only): issue https://github.com/gemrb/gemrb/issues/2648, PR https://github.com/gemrb/gemrb/pull/2649 (open). See [upstream-pr-submit-1207](/tasks/upstream-pr-submit-1207.md).
