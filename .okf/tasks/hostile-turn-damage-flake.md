---
type: task
title: 'hostile_turn: damage expects flake in parallel suite runs'
description: 'hostile_turn fails its three damage/combat expects in -j4 suite runs (the guard has not hit Player1 before the HP wait times out) and passes on rerun.'
status: draft
task_state: open
priority: 2
size: S
depends_on: []
parent: store-identify-drinks-press-coverage
touches: [tests/scenarios/hostile_turn.json]
verify: [hostile_turn]
tags: [testing, suite-fix, flake]
---

# hostile_turn: damage expects flake in parallel suite runs

## Goal
Make `hostile_turn` pass first time under `harness.py --all` (-j4), so `session.py finish` stops refusing merges as "flaky".

## Context
- 2026-12-05, `harness.py --all` in the store-identify-drinks-press-coverage worktree: 135/135 passed, but `hostile_turn` failed in parallel and passed on rerun. Run: `build/harness/runs/20261205-072659-hostile_turn` (that worktree).
- Failed expects: "Player1 took damage from 248", "the hit did DS damage (at least 9)", "combat outcome: Guard hit Torvak for at least 9 damage". The `UNTIL HPPercentLT(Player1,100)` wait timed out first; combat had started and 6 attacks were logged, so the guard's hits missed or landed after the wait.
- pitfalls.md line 35 already records this flake (combat timing). The same kind of fix for `bout_pacing` is in [bout-pacing-celgor-dies](/tasks/bout-pacing-celgor-dies.md).

## Approach
- Read the failed run's report: attack rolls (misses or too slow?). Then give the wait a longer timeout or a fixed seed / guaranteed hit (as bout_pacing did), without loosening the damage minimum.

## Done when
- `harness.py --all -j4 --retry 0` passes `hostile_turn` in three runs in a row.
