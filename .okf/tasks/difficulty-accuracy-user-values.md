---
type: task
title: 'Difficulty: user values for party to-hit and enemy saves'
description: 'Ask the user for the party to-hit and enemy save numbers per level; the port ships the task example values (+1/0/-1/-1 and -1/0/+1/+1).'
status: draft
task_state: done
parent: difficulty-player-accuracy
priority: 7
size: S
touches: [tools/difficulty.py, tests/scenarios/difficulty_player_accuracy.json]
tags: [rules, combat, needs-user]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# Difficulty: user values for party to-hit and enemy saves

## Why
[difficulty-player-accuracy](/tasks/difficulty-player-accuracy.md) built the mechanism with the task's example numbers, since the user had given none: party to-hit Easy +1, Balanced 0, Hard -1, Hideous -1; enemy save bonus Easy -1, Balanced 0, Hard +1, Hideous +1 (`tools/difficulty.py` `LEVELS` 5th and 6th columns). Enemy max HP (`difficulty-enemy-hp`) is in the same state.

## Do
- Ask the user for the values per level (Hideous could differ from Hard, e.g. party -2).
- Change `LEVELS` (enemy save values must agree within each monster to-hit bonus, `difficulty.save_bonus` asserts it) and the scenario `difficulty_player_accuracy`'s expected numbers.

## Done when
`LEVELS` holds the user's values and `difficulty_player_accuracy` passes with them.

## Result (user, 2026-12-11)
The user confirmed the values already in `tools/difficulty.py` `LEVELS`; nothing changes. The user wants more of the difficulty at Hard and Hideous to come from smarter enemies rather than more HP (see [difficulty-smarter-enemies-more](/tasks/difficulty-smarter-enemies-more.md)).
