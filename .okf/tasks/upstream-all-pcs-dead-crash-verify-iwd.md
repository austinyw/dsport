---
type: task
title: 'All-PCs-dead crash: reproduce and verify the fix on stock Icewind Dale'
description: 'The quicksave/rest crash with every PC dead was only shown on the Dark Sun build with a forced protagonist mode 2; reproduce it on a stock IWD install with GemRB master, then show the pr-upstream-all-pcs-dead-crash fix on the same path, before the push.'
status: draft
task_state: done
priority: 6
size: S
verify_none: 'upstream GemRB verification on stock IWD, no dsport build input changed; results below, tool tools/gemrb_allpcsdead_iwd_test.py'
parent: upstream-all-pcs-dead-crash-submit
depends_on: [/tasks/upstream-all-pcs-dead-crash.md]
touches: [.okf/tasks/upstream-all-pcs-dead-crash-verify-iwd.md, .okf/tasks/upstream-all-pcs-dead-crash.md, .okf/tasks/upstream-all-pcs-dead-crash-submit.md]
tags: [gemrb, upstream, crash, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T12:00:00Z
---

# All-PCs-dead crash: reproduce and verify the fix on stock Icewind Dale

## Goal
The bug and the fix of [upstream-all-pcs-dead-crash](/tasks/upstream-all-pcs-dead-crash.md) are shown on a stock setup as a GemRB maintainer would meet them, as "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) requires.

## Why (sent back by upstream-all-pcs-dead-crash-submit, 2026-12-05)
The work task's evidence (`tests/repro/all_pcs_dead_{save,rest,control}.json`) ran on the Dark Sun build with `GameSetProtagonistMode(2)` forced and a Death effect cast on all four PCs by the harness. Dark Sun is not a game GemRB ships, and the protagonist mode is faked, so it does not count as a real reproduction.

## Context
- The path only exists in protagonist mode 2 (IWD, IWD2): the death screen opens 10 ticks after the last PC is `STATE_DEAD`, with GameControl hotkeys still live. Quicksave (`CanSave`) crashes only when `CombatCounter` is 0 (death outside combat: trap, poison, script `Kill`); Rest asserts in `CanPartyRest`.
- Installs ([reference games](/reference/reference-games.md)): Icewind Dale (not EE) `D:\GOG Galaxy\Games\Icewind Dale Complete` is GemRB's `iwd` game type; IWD EE at `E:\SteamLibrary\steamapps\common\Icewind Dale Enhanced Edition`. Prefer the GOG IWD (stock GemRB target). The game folder is only read (`GamePath`), never written.
- Driving template: `tools/gemrb_nto_bgee_test.py` and the "Driving a GemRB build on a stock EE install" note in the MR conventions (cfg with `GamePath`, a copied `GUIScripts` whose `Start.py` loads a game and queues actions with `ExecuteString` / `SetTimer`). For IWD the scripts are `iwd/`. Kill the whole party outside combat with shipped means (e.g. `ExecuteString("Kill(Player1)")` ... for each slot, or a stock trap), then in the 10-tick window press the real hotkeys or call what they call (`GUISAVE.QuickSavePressed`, `MenuWindow.RestPress`).
- Builds: GemRB master at the PR's base (`722720dd5`, or rebased master) for before; `pr-upstream-all-pcs-dead-crash` (`D:\Downloads\gemrb\gemrb-wt\pr-upstream-all-pcs-dead-crash`) for after. Same trigger both times.

## Done when
Before: quicksave and rest each crash on stock IWD with master; after: neither crashes on the PR branch, and the death screen still opens. Results, the test script path and exact commands are recorded in [upstream-all-pcs-dead-crash](/tasks/upstream-all-pcs-dead-crash.md) and the PR draft's testing paragraph is updated to name the stock game. If it cannot be reproduced on stock IWD, record why and set [upstream-all-pcs-dead-crash-submit](/tasks/upstream-all-pcs-dead-crash-submit.md) for closing.

## Result (Claude, 2026-12-07)
Branch rebased onto `upstream/master` `6e16a31c2` (commit `f74183a3a`, signed; message's testing paragraph now names stock IWD). Builds: `gemrb-build/pcsdead-before-install` (master) and `pr-upstream-all-pcs-dead-crash-install`. Tool: `tools/gemrb_allpcsdead_iwd_test.py <install> <name> iwd <save|restcall|none>` (GOG IWD, new game, `CHARBASE` as Player1, stock `Kill(Myself)` outside combat; on `STATE_DEAD` the driver posts the real Q key (IWD `Keymap.ini` Quick Save) or the script calls `MenuWindow.RestPress()`).
- Quicksave (real Q, log shows `RunFunction(GUISAVE::QuickSavePressed)`): master exit 0xC0000005, 3 of 3 runs; PR keeps running, no save written, death screen opens (paused 3 s later), 3 of 3.
- Rest (`MenuWindow.RestPress()`, what IWD2's Z key runs; IWD binds no rest key): master exit 0xC0000409, 2 of 2; PR keeps running, 2 of 2, **but the death screen does not open** (pause 0): `RestPress`'s `SetTimedEvent(RealRestPress, 2)` replaces `DeathWindowEnd`. Pre-existing GUIScript issue, written into the PR text as not fixed here.
- Control (no key): death screen opens on both builds.
- IWD2 (Q and Z keys) not driven: its new game opens Hedron's dialog (10HEDRON) and posted number keys go to the keymap, not the dialog, so the party cannot be killed.
- Unit tests 284/284, `upstream_check.py lint` 0 findings, clang-format 17 clean on the changed lines. Drafts in `D:\Downloads\gemrb\pr-text` rewritten: the old text claimed an IWD test with pregenerated characters that never ran, and the GetPC paragraph was stale (`b005405cc`, PR #2630, merged 2026-12-06).
