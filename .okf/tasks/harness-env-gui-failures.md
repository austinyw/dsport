---
type: task
title: 'Harness: GUI scenarios fail on main and worktrees alike (2026-12-03 evening)'
description: 'start_menu, pause_save_name/quit, store_services/window, talk_click_far_serf, yes_no_exit failed together around 19:00 on 2026-12-03, on main''s build too; an hour earlier they passed.'
status: draft
task_state: open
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
