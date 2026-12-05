---
type: reference
title: "GemRB as a library (logic ticks without a window)"
description: "What it takes to step DS1 game ticks headless through gemrb_core (UseAsLibrary=1), what breaks, and how fast it is."
status: draft
tags: [harness, testing, gemrb, performance]
resource: tools/lib_ticks/logic_poc.cpp
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T12:00:00Z
---

# GemRB as a library (logic ticks without a window)

Proof of concept from task [gemrb-library-logic-runner](/tasks/gemrb-library-logic-runner.md), checked on the 0.9.5 ship tree (`gemrb-wt\ship`, build `gemrb-build\ship`). Run it with `tools/lib_ticks.py [area] [ticks] [action ...]`. The script builds `tools/lib_ticks/logic_poc.cpp` against the ship build with CMake, writes a `UseAsLibrary=1` cfg for `paths.GAME` and runs the driver. Set `DS_OUT=<main>\build` in a worktree that has no game build of its own.

## What a headless tick needs (beyond the GemRB docs example)
- **A GUI script engine object.** `UseAsLibrary` leaves `Interface::guiscript` null, but the core calls it without a null check: `pcf_xp` (`LUCommon.CanLevelUp`, on every PC), `Game::UpdateScripts` (`GUIWORLD.DeathWindow` when there is no party, `PartyReform`), `Clock.UpdateClock`, `LUCommon.ApplyFeats` and `LoadScreen.*`. The driver puts in a stub `ScriptEngine` that returns a null `Parameter` (`Value<T>()` is `T{}`) and counts the calls.
- **A GameControl.** `Scriptable::TickScripting` reads `core->GetGameControl()->Viewport()` and `Map::UpdateScripts` reads its dialogue flags, so the driver calls `Interface::StartGameControl` (no window or video is needed). A new GameControl has `DF_FREEZE_SCRIPTS` (8) set, and while it is set no actor script runs: clear it.
- `guiscript` and `StartGameControl` are private. The driver reaches them through member pointers made by explicit template instantiation, so it depends on the 0.9.5 class layout. A runner kept for a long time needs a small engine hook instead.
- **A party.** `Interface::LoadGame(nullptr)` loads the default GAM (`darksun.gam`) and its area, then `GameData::LoadCreature("protagon", 1)` adds Player1. Because the area loaded before the PC existed, add the PC with `Map::AddActor`. Pregen and custom parties are built in Python (`SetupGame.py`, `DSCharGenRules`), so a runner has to do that in C++.
- **One tick** is what `GlobalTimer::Update` does outside fades: `Map::UpdateEffects`, `Map::UpdateProjectiles`, `Game::AdvanceTime(1)`, `RealTime++`. Then `Game::UpdateScripts` runs, as `Interface::GameLoop` does.

## What breaks
- **Dialogs.** `BeginDialog` calls `Interface::SetCutSceneMode`, which calls `WindowManager::SetCursorFeedback` on a null window manager, and that is an access violation. The default start area D1RG2A crashes this way on its opening dialog, so anything with a dialog, a cutscene or input stays on the harness.
- Rules that live in Python (chargen, the rest window and dream, level-up) are not run: the stub answers them with defaults.

## Speed (2026-12-05)
- D1RG03 with one PC: 10-28 ms per 1000 ticks, which is about 2400-6300 times real time (1000 ticks are 66.7 s of play). Start-up takes 1.3-2.9 s (engine init, GAM, area).
- The harness `rest_clock` run in the same area takes 20 s wall clock (18.1 s from start to done).
- A logic-only scenario would take about 2 s instead of 13-20 s. Nearly all of that is start-up, which one process could pay once for many scenarios.
