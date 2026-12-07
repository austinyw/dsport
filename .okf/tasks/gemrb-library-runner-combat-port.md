---
type: task
title: 'Library runner: port a combat scenario (attack hit frames on the tick clock)'
description: 'The runner now steps animations on game ticks (gemrb-library-runner-anim-clock). Check that a melee attack reaches its hit frame headless, by adding the combat step to lib_ticks.to_commands and porting one combat scenario; re-run the baf scenarios on a worktree DS1 build.'
status: draft
task_state: proposed
parent: gemrb-library-runner-anim-clock
priority: 5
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
