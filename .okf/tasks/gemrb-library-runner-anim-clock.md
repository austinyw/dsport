---
type: task
title: 'Library runner: advance actor animations on game ticks, so deaths and attacks finish headless'
description: 'GemRB animations advance by wall-clock time (Animation::NextFrame, GetMilliseconds) and only while drawing (Actor::UpdateDrawingState). Headless, a killed creature stays in IE_ANI_DIE and never becomes STATE_DEAD, and a melee attack never reaches its hit frame. Find a way to step animations per game tick in tools/lib_ticks/logic_runner.cpp.'
status: draft
task_state: proposed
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
