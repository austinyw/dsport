---
type: task
title: 'Library runner: advance actor animations on game ticks, so deaths and attacks finish headless'
description: 'GemRB animations advance by wall-clock time (Animation::NextFrame, GetMilliseconds) and only while drawing (Actor::UpdateDrawingState). Headless, a killed creature stays in IE_ANI_DIE and never becomes STATE_DEAD, and a melee attack never reaches its hit frame. Find a way to step animations per game tick in tools/lib_ticks/logic_runner.cpp.'
status: draft
task_state: done
parent: gemrb-library-logic-runner-build
priority: 5
size: M
touches: [tools/lib_ticks/, tools/lib_ticks.py]
tags: [harness, performance, testing, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T12:00:00Z
---

# Library runner: animations on game ticks

## Goal
Scenarios with a death or a melee attack (`range_creature_pair`, combat scenarios) pass on the library runner as on the harness.

## Context
- Found in [gemrb-library-logic-runner-build](/tasks/gemrb-library-logic-runner-build.md): `range_creature_pair` passes its first half on the runner, then `ActionOverride("DS260",Kill(Myself))` never counts the Wyvern as dead. `Actor::CheckOnDeath` waits while the stance is `IE_ANI_DIE`; the switch to `IE_ANI_TWITCH` happens in `Actor::UpdateActorState` once the stance animation has `endReached`, and only `Actor::AdvanceAnimations` (from `UpdateDrawingState`, called by `Map::DrawMap`) moves frames. `Animation::NextFrame` moves them by `GetMilliseconds()`, not by game ticks (ship tree `core/Animation.cpp:87`).
- The same holds for `attackProjectile` (fires on frame 8 of the attack animation, `Actor::UpdateActorState`).

## Approach
1. Try calling `UpdateDrawingState` (or `AdvanceAnimations`) for each actor of the current map once per tick and see how far wall time carries a death at runner speed (a tick is about 0.03 ms).
2. If frames need 66 ms of wall time each, look for a way to step them by tick: an engine hook (a time source for game animations, an upstream PR task) or a runner-side workaround. Record which one and why.
3. Port `range_creature_pair` and one combat scenario.

## Done when
`range_creature_pair` passes on `tools/lib_ticks.py run`, with the same expects as the harness.

## Outcome (2026-12-06)
Runner-side fix, no engine change. `tools/lib_ticks/logic_runner.cpp` now does three things:
1. **Game clock**: `InstallGameClock` points `gemrb_core.dll`'s imports of msvcp140 `_Query_perf_counter`/`_Query_perf_frequency` (what the inline `GetMilliseconds()` → `steady_clock::now()` calls) and kernel32 `QueryPerformanceCounter`/`Frequency` at a 15 Hz counter that `TickOnce` steps once per tick. Log: `RUN clock stl=2 kernel32=1`.
2. **`update_scripts`**: it was the real blocker. `Interface::IsFreezed()` is `!update_scripts`, only `GameLoop` sets it, and while it is false `Animation::NextFrame` holds game animations as paused. With the clock alone, DS260's die animation stayed at frame 0/2. `TickOnce` now sets the flag as `GameLoop` does.
3. **Animations**: `UpdateDrawingState` on every actor of the current area after `UpdateScripts`, as `Map::DrawMap` does.

Evidence: `lib_ticks.py run range_creature_pair` gives `PASS` (57 ticks). The debug batch with `INFO DS260` shows stance 5 → 9 with `endReached`, then `state=800`, `Dead("DS260")` ok. `init_arm_sets`, `creature_items` and `pickup_given` still pass. `creature_equipment` still crashes on its dialog at tick 9, as before. These runs used main's DS1 build (`DS_OUT`). The `baf` scenarios (`set_area_script`, `baf_roundtrip`) were not re-run, so that the scenario BCS would not be written into main's override. The attack hit frame is untested: [gemrb-library-runner-combat-port](/tasks/gemrb-library-runner-combat-port.md).
