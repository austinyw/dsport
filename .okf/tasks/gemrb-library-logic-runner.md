---
type: task
title: 'Logic tests on GemRB as a library: step game ticks faster than real time'
description: 'GemRB''s UseAsLibrary mode starts the engine with no display, Python or window manager. A small C++ driver could load the DS build, call game->UpdateScripts() in a tight loop and check globals, stats and effects: script, rules and effect tests without frame pacing.'
status: draft
task_state: open
priority: 5
size: L
depends_on: []
touches: [tools/lib_ticks.py, tools/lib_ticks/]
verify_none: a proof of concept beside the harness (tools/lib_ticks*); it changes no game file, scenario or run tool, and its own run is the check (Result)
tags: [harness, performance, testing, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T01:15:00Z
---

# Logic tests on GemRB as a library

## Goal
Tests of translated scripts, effects and rules run many times faster than real time, with no window, by driving GemRB's core as a library.

## Context
- https://gemrb.org/Dev-docs.html#using-gemrb-libraries-in-external-projects ("experimental ... No API or ABI compatibility guarantees"): link `gemrb_core`, build `CoreSettings` (or `LoadFromArgs`), construct `Interface`; the cfg needs `UseAsLibrary=1` and an explicit `GameType`. The example loads a game with the `SaveGameMgr` importer and `core->SetGame(game)`, reads a map, and ends with `delete game; core->SetGame(nullptr); VideoDriver.reset();`. Its build line is Linux `g++` against `libgemrb_core.so`; here it means MSVC against our `gemrb_core` DLL/lib from `gemrb_build.py`.
- `UseAsLibrary` (in our 0.9.5 ship tree too) skips, in `Interface`: the fog renderer and the **GUI script engine (no Python, so no DSHarness)**, `CreateDisplay`, sprites and fonts, the window manager and game window, the keymap, `LoadProgress`.
- `Interface::GameLoop` already copes with no `GameControl`: `game->UpdateScripts()` runs the area and actor scripts, actions and effects. Game time is its own 15 ticks/s clock (`HIDDEN_FPS` note in harness.py), and the normal loop paces it to real time; a driver calling `UpdateScripts()` (and whatever advances the game clock per tick) in a loop is not paced. That speed-up is the point: [harness-dummy-video](/tasks/harness-dummy-video.md) showed rendering is only ~9% of a run.
- Out of scope for this mode: anything that needs Python, the GUI, dialogs (`DialogHandler` lives with GameControl) or input; those stay on the harness.

## Approach
1. Proof of concept: a C++ program built against the ship tree that loads the DS1 build (cfg with `UseAsLibrary=1`, `GameType=darksun`), loads a save from `tests/` fixtures, steps N ticks, prints a global and an actor stat. Check what must be called per tick besides `UpdateScripts()` (game time, `Map::UpdateScripts`, effect queues) by reading `Interface::Main` / `GSUpdate`.
2. If it holds: a tiny scenario format (start save, ticks, expects on globals/stats/effects) and a runner beside `harness.py`; port a few logic scenarios (e.g. rest_clock, rule_tables, strength_bonus) and compare time.

## Done when
The proof of concept runs a DS1 save for N ticks headless and reports the time per 1000 ticks against a harness run of the same scenario; the task then says whether a runner is worth building.

## Result (2026-12-05)
The PoC works. `tools/lib_ticks.py D1RG03 15000 'SetGlobal("DS_AREA","GLOBAL",1042)' 'SetGlobalTimer("POCT","GLOBAL",30)'` builds `tools/lib_ticks/logic_poc.cpp` against the ship build and runs DS1 headless (no window, no Python). It steps 15,000 ticks in 0.16-0.30 s, which is 10-28 ms per 1000 ticks or about 2400-6300 times real time. Start-up takes 1.3-2.9 s. GameTime goes 36000 -> 51000, the action's global is set, and the timer expires as scripted. For comparison, main's recorded `rest_clock` harness run in the same area (`build/harness/runs/20261205-014344-rest_clock`) took 20 s wall clock, 18.1 s from start to done. No DS1 save fixture exists under `tests/`, so the PoC starts a new game: the default GAM plus Player1 `protagon`, as `SetupGame.py` party 0 does.

The task's assumptions did not hold in three places. Library mode does not run ticks by itself:
- the core calls the null GUI script engine (level-up check on every PC, death window, clock), so the driver puts in a stub engine;
- actor scripts need a GameControl, so the driver calls the private `StartGameControl` and clears `DF_FREEZE_SCRIPTS`;
- **dialogs crash**, because `BeginDialog` reaches the null WindowManager. The default start area D1RG2A crashes this way on its opening dialog.

Details are in [GemRB as a library](/testing/gemrb-library-mode.md) and in gemrb-facts "Startup and files".

**Is a runner worth building?** Yes, for logic-only scenarios: no dialog, cutscene, click or GUI step, and no rule that lives in Python. Such a scenario would take about 2 s instead of 13-20 s, and the time is almost all start-up, which one process can pay once for many scenarios. Two costs come with it:
- the private-member access ties the driver to the 0.9.5 layout;
- the party (pregens, custom drafts) has to be built in C++.

Filed as [gemrb-library-logic-runner-build](/tasks/gemrb-library-logic-runner-build.md) (proposed).

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: erge refused (nothing merged), the suite gate (finish-suite-gate): ds1: no suite receipt (D:\Downloads\gemrb\dsport\.claude\worktrees\gemrb-library-logic-runner\build\receipt-ds1.json): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all` in the worktree (after its build), commit, then finish again ds2: no suite receipt (D:\Downloads\gemrb\dsport\.claude\worktrees\gemrb-library-logic-runner\build\receipt-ds2.json): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all --ds2` in the worktree (after its build), commit, then finish again

- check-done-when: pass - I built and ran `tools/lib_ticks.py D1RG03 15000 ...` (DS_OUT=main build), which printed `startup_s=1.386 ticks=15000 run_s=0.144 ms_per_1000_ticks=9.6 realtime_x=6959` and gametime 36000 -> 51000, and the task compares this with main's harness rest_clock report (`PASS expects 6/6, 20s` in d1rg03) and answers whether a runner is worth building (yes, for logic-only scenarios).
- check-scenarios: n/a - `git diff main...HEAD --name-only -- tests/` is empty, so no scenario was added or changed.
- check-loosened: n/a - the branch touches nothing under tests/, so no expect, wait or timeout changed.
- check-todo-delta: n/a - this is a standalone PoC tool (tools/lib_ticks*), not a translator or script-patch task.
- check-followups: pass - gemrb-library-logic-runner-build.md (proposed) covers the runner, porting scenarios, building the party in C++ and guarding dialogs, all new scope beyond this task's PoC-and-recommendation "Done when".
