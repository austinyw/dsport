---
type: task
title: 'Scenario click_far_object fails "PC not adjacent to statue" under load'
description: 'click_far_object failed 1 of 3 full harness --all -j4 runs on 2026-12-03: step 9 py assertion "PC not adjacent to statue: (3012,4350)", the PC ended ~410 px south of the statue (3012,3939).'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/click_far_object.json]
tags: [testing, harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T08:10:00Z
---

# Scenario click_far_object fails "PC not adjacent to statue" under load

## Goal
In follow-clone-flaky's third `harness.py --all -j4 --retry 0` run (2026-12-03), `click_far_object` failed after 24 s with step 9's `py` assertion `PC not adjacent to statue: (3012,4350)` (expected within 180 px of (3012,3939)). It passed in the other two runs. The x matches, so the PC may have stopped short on the way up, or `DSHPOS` was read before the walk ended.

## Context
[Scenario format](/testing/scenario-format.md) (waits under `-j4` load: poll with `until` for the state, not a fixed `wait`). Failing report was in the follow-clone-flaky worktree's `build/harness/runs/20261203-075447-click_far_object` (gone after the worktree is dropped).

## Approach
Run `harness.py --all -j4 --retry 0 click_far_object` eight times, read a failing run's `events.jsonl` and last shot. If the position is read too early, wait with an `until` on the arrival (a value the arrival sets, not the starting value).

## Done when
`click_far_object` passes 8/8 in parallel and in three `harness.py --all` runs in a row without reruns.

## Outcome (2026-12-03)
Cause: the harness writes Player1's start position into `DSHPOS` before `ready` (`DSHarness.POS_VAR`), and the failing read `(3012,4350)` is exactly `start.pos`. The `SaveObjectLocation` action queued by step 9's `do` had not run within its 200 ms under `-j4` load, so the `py` check read the stale start position; the PC had arrived (the S067E77F dialog only opens on arrival). Fix: clear `DSHPOS` with a `py` step, queue the `SaveObjectLocation`, then `until` `!Global("DSHPOS","GLOBAL",0)` before checking. Result: 8/8 in parallel (`--all -j4 --retry 0`, 39 s).Three full `harness.py --all -j4 --retry 0` runs in a row: 121/121 each (522 s, 514 s, 528 s).
