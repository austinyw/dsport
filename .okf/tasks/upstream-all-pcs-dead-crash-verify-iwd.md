---
type: task
title: 'All-PCs-dead crash: reproduce and verify the fix on stock Icewind Dale'
description: 'The quicksave/rest crash with every PC dead was only shown on the Dark Sun build with a forced protagonist mode 2; reproduce it on a stock IWD install with GemRB master, then show the pr-upstream-all-pcs-dead-crash fix on the same path, before the push.'
status: draft
task_state: proposed
priority: 6
size: S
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
