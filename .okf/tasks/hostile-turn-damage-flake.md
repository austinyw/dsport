---
type: task
title: 'hostile_turn: damage expects flake in parallel suite runs'
description: 'hostile_turn fails its three damage/combat expects in -j4 suite runs (the guard has not hit Player1 before the HP wait times out) and passes on rerun.'
status: draft
task_state: done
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

Result: the HP wait went from 15 s to 45 s; three `harness.py --all -j4 --retry 0` runs passed 135/135, with `hostile_turn` passing first time in each (24, 27, 17 s).

## Context
- 2026-12-05, `harness.py --all` in the store-identify-drinks-press-coverage worktree: 135/135 passed, but `hostile_turn` failed in parallel and passed on rerun. Run: `build/harness/runs/20261205-072659-hostile_turn` (that worktree).
- Failed expects: "Player1 took damage from 248", "the hit did DS damage (at least 9)", "combat outcome: Guard hit Torvak for at least 9 damage". The `UNTIL HPPercentLT(Player1,100)` wait timed out first; combat had started and 6 attacks were logged, so the guard's hits missed or landed after the wait.
- pitfalls.md line 35 already records this flake (combat timing). The same kind of fix for `bout_pacing` is in [bout-pacing-celgor-dies](/tasks/bout-pacing-celgor-dies.md).

## Approach
- Read the failed run's report: attack rolls (misses or too slow?). Then give the wait a longer timeout or a fixed seed / guaranteed hit (as bout_pacing did), without loosening the damage minimum.

## Result (2026-12-05)
- The failed run's folder was gone (its worktree was removed), so it was measured again: four parallel runs of `hostile_turn` alone all passed, and the first hit on Torvak landed 0.3, 0.6, 3.3 and 6.9 s after `CombatCounterGT(0)` (guard attacks: miss, miss, hit, hit in one run). Six attacks without a hit, as in the failed run, is a run of misses (2 attacks a round) that a loaded machine stretches past 15 s.
- Fix: the `UNTIL HPPercentLT(Player1,100)` wait went from 15 s to 45 s, and the scenario timeout from 60 s to 90 s to make room. An `until` ends as soon as it holds, so passing runs take no longer. The damage minimum (9) and the `combat` hit expect are unchanged. Dice cannot be pinned yet ([upstream-rng-seed](/tasks/upstream-rng-seed.md)).

## Done when
- `harness.py --all -j4 --retry 0` passes `hostile_turn` in three runs in a row.
