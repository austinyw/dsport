---
type: task
title: 'Make in-game press steps wait for the driver and the sentinel'
description: 'An in-game press step counts its time from when it is emitted, while the driver needs ~0.5 s to post the click; menu presses already wait for driver.ack and the F11 sentinel.'
status: draft
task_state: in-progress
parent: harness-lost-click-after-save
priority: 6
size: S
touches: [gemrb/GUIScripts/darksun/DSHarness.py]
tags: [harness, workflow]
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
