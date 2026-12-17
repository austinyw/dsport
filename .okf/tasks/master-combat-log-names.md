---
type: task
title: Recognize Actor/COMBAT attack headers on master
description: Recognize Actor/COMBAT attack headers on master.
status: draft
task_state: done
result: 'harness RE_ATTACK takes Actor/DEBUG and Actor/COMBAT headers; hostile_turn and bout_pacing pass on ship (1/1) and master (5/5) with unchanged assertions'
verify: [hostile_turn, bout_pacing]
parent: master-dialog-start
priority: 5
size: M
depends_on: [/tasks/master-dialog-start.md]
touches: [tools/harness.py, tests/scenarios/bout_pacing.json, tests/scenarios/hostile_turn.json]
tags: [gemrb, compatibility, harness]
---
# Recognize Actor/COMBAT attack headers on master

## Goal
Support Actor/DEBUG and Actor/COMBAT headers after f728a909a. Check damage attribution and attack boundaries. Done when hostile_turn and bout_pacing pass with named combatants on master and ship without relaxing any assertion.

See [six-case reproduction](/reference/gemrb-reference.md#master-dialog-recheck).

## Result

Only `RE_ATTACK` in `tools/harness.py` changed (also used by `tools/lib_ticks.py`). The scenarios already name their combatants, so their files are unchanged.

- Master: `pr-isover-tile-edge-install` (5a9dff654, which contains f728a909a, plus the uncommitted-at-build IsOver tile-edge fix), game rebuilt with `DS_GEMRB` set and `build_game.py b`. `harness.py --all -j 2 --retry 0 bout_pacing hostile_turn`: 5/5 runs pass both. Ship: both pass.
- The same master logs through the old and the new regex: hostile_turn 2 unnamed rolls of 2 -> 0; bout_pacing 8 of 8 -> 0. On the ship logs the old and new counts are equal.
- Damage attribution: the hostile_turn hit on master is Guard -> Torvak 15. In bout_pacing the 14 damage lines that stay unnamed follow no roll of their own, so the parser keeps them as "Damage", as on ship (8 there).
- Attack boundaries: in all four compared logs each parsed roll has the names of the nearest header above it. Headers without a roll are closed by the next header, as on ship (master 2, ship 5 in bout_pacing).
