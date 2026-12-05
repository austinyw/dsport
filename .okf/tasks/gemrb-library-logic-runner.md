---
type: task
title: 'Logic tests on GemRB as a library: step game ticks faster than real time'
description: 'GemRB''s UseAsLibrary mode starts the engine with no display, Python or window manager. A small C++ driver could load the DS build, call game->UpdateScripts() in a tight loop and check globals, stats and effects: script, rules and effect tests without frame pacing.'
status: draft
task_state: open
priority: 5
size: L
depends_on: []
touches: [tools/gemrb_build.py]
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
