---
type: task
title: 'Harness: GUI scenarios fail on main and worktrees alike (2026-12-03 evening)'
description: 'start_menu, pause_save_name/quit, store_services/window, talk_click_far_serf, yes_no_exit failed together around 19:00 on 2026-12-03, on main''s build too; an hour earlier they passed.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tools/harness.py, gemrb/GUIScripts/darksun/DSHarness.py]
tags: [harness, scenarios]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Harness: GUI scenarios fail together

**Opened (agent, 2026-12-03):** from [ds1-exits-follow-calls](/tasks/ds1-exits-follow-calls.md). At 18:32 the DS1 suite passed 127/128 in that worktree. From about 18:56 on, with nothing in the worktree changed but one scenario, these failed every time, also one at a time (`-j 1`): start_menu (`press ['WIN_START', 4]: control is hidden`), pause_save_name/quit (`no window DSSAVENAME`), store_services and store_window (DSStore.py:411 TypeError), talk_click_far_serf (dialog did not start), yes_no_exit (`click: the target is off screen`, mouse [576, 360]: the view stayed at the area origin). start_menu failed the same way on main's build (`--stale-ok`). Other workers ran GemRB harness runs at the same time (3 to 13 gemrb.exe). The GemRB install was unchanged. With `--record` (DebugMode=4, slower ticks) start_menu and yes_no_exit pass; without it they fail every time: a timing change, not the scenarios.

## Do
- Rerun these on main with no other harness run going. If they pass, find what concurrent runs share (hidden desktop names are `dsharness<n>` in every worktree, the GemRB install, a user-level GemRB file) and isolate it.
- If they still fail, bisect main's commits from 2026-12-03 afternoon (tavern-drinks-rumors touched the store GUI).

## Done when
The suite passes again with other workers running, or this file names the cause.

## Result (2026-12-03)
- The 7 scenarios no longer fail: main's baseline passed 130/130 at 21:48 (`fb2db41`) and 23:34 (`9254169`), and all 7 (`start_menu`, `pause_save_name`, `pause_save_quit`, `store_services`, `store_window`, `talk_click_far_serf`, `yes_no_exit`) passed 7/7 at `-j 1 --retry 0` (194s) and 7/7 at `-j 4 --retry 0` (77s) in this worktree while 5-8 other `gemrb.exe` processes (main + another worktree) ran concurrently. `ship-install` (`gemrb.exe`, `SDL2.dll`) was untouched (Dec 1 / Mar 23).
- Cause of the 18:56 episode: every symptom (missed mouse `press`/`click`, `yes_no_exit` stuck at the area origin `mouse [576, 360]` from top-left edge scrolling, passing with `--record` / `DebugMode=4`) matches SDL 2.0.22's `WM_MOUSELEAVE` uninitialised-`POINT` bug on the hidden desktop ([harness-mouseleave-garbage](/tasks/harness-mouseleave-garbage.md), [Building GemRB from source](/reference/gemrb-source-build.md)): passing with the shipped `SDL2.dll` depends on stack garbage and can flip under different process/timing state.
- Isolated the one OS resource concurrent `harness.py` runs across worktrees and main still shared: `tools/harness.py` now names hidden desktops `dsharness_<pid>[_<slot>]` instead of `dsharness[<slot>]` (since `CreateDesktopW` opens an existing desktop by name), documented in [Play-test harness](/testing/play-test-harness.md). Verified single run (`start_menu`, 14s) and parallel run (`-j 4 --retry 0`, 7/7).
