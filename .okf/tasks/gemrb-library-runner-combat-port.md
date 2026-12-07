---
type: task
title: 'Library runner: port a combat scenario (attack hit frames on the tick clock)'
description: 'The runner now steps animations on game ticks (gemrb-library-runner-anim-clock). Check that a melee attack reaches its hit frame headless, by adding the combat step to lib_ticks.to_commands and porting one combat scenario; re-run the baf scenarios on a worktree DS1 build.'
status: draft
task_state: done
verify_none: 'library runner tool (tools/lib_ticks.py, not a build input or harness scenario); proved by lib_ticks.py run passing range_copy_loop, set_area_script, baf_roundtrip and all 4 other qualifying scenarios (7/7 in 19.2 s) on the worktree DS1 build'
result: 'Added combat step support to tools/lib_ticks.py (harness.parse_combat / eval_combat_expect on per-scenario stdout); range_copy_loop (melee hits + damage on tick clock, 10.5 s vs harness 23.9 s), set_area_script and baf_roundtrip all pass on worktree DS1 build (7/7 batch in 19.2 s)'
parent: gemrb-library-runner-anim-clock
priority: 2
size: M
touches: [tools/lib_ticks/, tools/lib_ticks.py]
tags: [harness, performance, testing, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T21:40:00Z
---

# Library runner: port a combat scenario

## Goal
One combat scenario passes on `tools/lib_ticks.py run` with the harness's expects. That proves attacks (`attackProjectile` on frame 8 of the attack animation, `Actor::UpdateActorState`) work on the runner's tick clock.

## Context
- [gemrb-library-runner-anim-clock](/tasks/gemrb-library-runner-anim-clock.md) made deaths finish headless: a game clock, `update_scripts`, and `UpdateDrawingState` per tick. See "Animations on game ticks" in `.okf/testing/gemrb-library-mode.md`. Attacks use the same path but are untested.
- `lib_ticks.to_commands` prints SKIP for `combat` steps. Look at what the harness's `combat` step does (tools/harness.py) and map it to runner commands.
- Also re-run `set_area_script` and `baf_roundtrip` on a worktree DS1 build. The parent task ran against main's build and skipped them, so that their BCS would not be written into main's override.

## Done when
A combat scenario and both `baf` scenarios pass on the runner.

## Result (2026-12-07)
- Added `combat` step support to `tools/lib_ticks.py`: `to_commands` accepts `combat` dicts (without `death`), and `run_batch` captures each scenario's GemRB stdout slice between `RUN scn` and `RUN end` and evaluates it with `harness.parse_combat` and `harness.eval_combat_expect`.
- Built DS1 (`build_game.py ab`) in the worktree and ran `tools/lib_ticks.py run range_copy_loop set_area_script baf_roundtrip init_arm_sets creature_items pickup_given range_creature_pair`: **7/7 PASS in 19.2 s** (`range_copy_loop` setup 1.28 s / run 11.49 s / 231 ticks; `set_area_script` 1.04 s / 0.01 s / 8 ticks; `baf_roundtrip` 0.90 s / 0.05 s / 89 ticks).
- Verified `scn_combat.log` for `range_copy_loop`: `[Actor/DEBUG]: Performattack for Castle Guard, target is: Torvak`, `[Attack/COMBAT]: ... [Hit]` / `[Missed]`, and `[Actor/COMBAT]: 4` and `10 unknown damage taken` — melee attack hit frames work headless on the runner's tick clock with no C++ changes.
- Timed `lib_ticks.py run --harness range_copy_loop`: runner `0.91 s + 9.58 s` (10.5 s) vs harness `23.9 s`.
- Updated `.okf/testing/gemrb-library-mode.md`.
