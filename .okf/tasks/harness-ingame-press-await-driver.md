---
type: task
title: 'Make in-game press steps wait for the driver and the sentinel'
description: 'An in-game press step counts its time from when it is emitted, while the driver needs ~0.5 s to post the click; menu presses already wait for driver.ack and the F11 sentinel.'
status: draft
task_state: done
parent: harness-lost-click-after-save
priority: 6
size: S
touches: [gemrb/GUIScripts/darksun/DSHarness.py]
tags: [harness, workflow]
verify: [pause_save_name, pause_save_quit, chargen_clicks, start_menu, store_services, item_identify, load_game, tavern_drinks]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T21:20:00Z
sources:
  - id: harness-lost-click-after-save
    resource: /tasks/harness-lost-click-after-save.md
    title: 'Find why a click right after a save and a window open is lost'
---

# Make in-game press steps wait for the driver and the sentinel

## Goal
An in-game `press` step's `time` counts from when the driver has posted the click and GemRB has handled it, as menu presses do, so a slow driver or game cannot run the next step early.

## Context
- Found in [harness-lost-click-after-save](/tasks/harness-lost-click-after-save.md): in `DSHarness` the in-game `press` sets `wait_until = now + time` when it emits the click. The driver takes about 0.5 s per press click (window centring, 100 ms delay, 300 ms hover), and more when a screenshot keeps it behind; in one run the up was posted ~0.2 s before the next step's check ran. The menu path (`_MenuTick`) uses `press_wait` (F11 sentinel or the window hidden) and `_AwaitDriver`.

## Approach
Reuse the `press_wait` logic in the in-game Tick (or `_AwaitDriver` + sentinel), then run the suite's press scenarios (`pause_save_*`, `store_*`, `chargen_clicks`, `start_menu`).

## Done when
In-game presses wait for the driver; the suite passes.

## Result (2026-12-05)
- In-game `press` now sets `press_wait` like the menu path; both use `_PressWaitDone` (F11 sentinel fired, or the pressed window hidden/closed, or 15 s), then the step's `time` starts.
- Measuring `pause_save_name` showed three presses waiting the full 15 s (the 2nd and 3rd "Save game", "Quit"). Cause, a GemRB bug: `UnRegisterHotKeyCallback` erases every global hotkey on the key (`FunctionTargetsEqual` is true for any two method callbacks), and a closed window is deleted only at the next `MakeWindow`; so the old DSSAVENAME's sentinel, deleted while the next "Save game" opened a new DSSAVENAME, unbound DSPAUSE's sentinel before its F11 arrived. Fix: a new sentinel per press, deleted (by the kept button object, since `GetControl` no longer finds controls of a closed window) when the press is done. `pause_save_name` 68 s -> 39 s; the press scenarios (chargen_clicks, item_identify, load_game, pause_save_*, start_menu, store_*, tavern_drinks) pass.
- Documented in gemrb-facts ("Deleting a button with a global hotkey") and pitfalls; follow-up [upstream-hotkey-unregister-all](/tasks/upstream-hotkey-unregister-all.md) (proposed).
- Suites on the final code: DS1 `harness.py --all` 136/136; DS2 `--all --ds2` 17/18, the one failure ds2_journal_end (no press steps) fails in main's baseline too (ds2-journal-end-trace-mismatch).

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: harness-ingame-press-await-driver: ds1: flaky (passed only on rerun): store_window, talk_click_far_serf harness-ingame-press-await-driver: ds2: accepted failures (they fail in main's baseline too): ds2_journal_end harness-ingame-press-await-driver: merge refused (nothing merged), the suite gate (finish-suite-gate): task harness-ingame-press-await-driver has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - The diff makes the in-game `press` set `press_wait` and wait in `_PressWaitDone` (F11 sentinel or window hidden, 15 s cap); my DS1 `harness.py --all -j 4` ended "136/136 passed in 1236s (-j4)" with exit=0, including every press scenario (chargen_clicks, item_identify, load_game, pause_save_*, start_menu, store_services, tavern_drinks); DS2 `--all --ds2` was 17/18, and the one failure (ds2_journal_end, no press steps) shows "(trace var mismatch!)", which matches the open task ds2-journal-end-trace-mismatch.
- check-scenarios: n/a - `git diff main...HEAD -- tests/` is empty (0 lines), so the branch adds or changes no scenario.
- check-loosened: pass - `git diff main...HEAD -- tests/` is empty, so no expect, wait or timeout was changed or removed.
- check-todo-delta: n/a - This is a harness change in DSHarness.py, not a ds1_/ds2_ translator change or a script patch.
- check-followups: pass - The only new task, upstream-hotkey-unregister-all (proposed), is about reporting or fixing a GemRB bug upstream; the harness already works around it here, so it is new scope and not part of this task's "Done when".
- Fixed (2026-12-06): added the `verify:` line (the press scenarios measured in the Result). The receipts from the 2026-12-05 suites stay valid: this commit edits only .okf/.
- Then merged main (2026-12-06), because main's DS2 baseline is now 20/20 and ds2_journal_end would no longer be an accepted failure. Conflicts were only in gemrb-facts.md and pitfalls.md, and both sides were kept. Suites on the merge (9e1e2166): DS1 `--all -j 4` 136/136 (pickup_pile flaky), DS2 `--all --ds2 -j 2` 20/20 (ds2_death_give flaky: the D2RG44 temple load, main pitfall "travels to D2RG44"). A first DS2 `-j 4` run, with ~15 GemRB instances from other workers, had ds2_allegiance, ds2_door and ds2_journal_end time out in area loading before the harness's first step; these runs have no press steps. ds2_allegiance alone then passed 3/3 (36 s, 34 s, 44 s). Both receipts' keys match the tip, and neither lists a failure.
