---
type: task
title: 'Difficulty: confirm enemy HP percentages'
description: 'The user picks the enemy max HP % per level; the build uses the proposed -10/0/+10/+25 % until then.'
status: draft
task_state: done
parent: difficulty-enemy-hp
priority: 7
size: S
depends_on: [/tasks/difficulty-enemy-hp.md]
touches: [tools/difficulty.py, tests/scenarios/]
tags: [rules, combat, needs-user]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# Difficulty: confirm enemy HP percentages

## Why
[difficulty-enemy-hp](/tasks/difficulty-enemy-hp.md) asked for "values from the user" and proposed Easy -10 %, Balanced 0, Hard +10 %, Hideous +25 %. No user values were on record, so the build uses the proposal (`tools/difficulty.py` `LEVELS`, 4th column).

## Do
- Ask the user for the four percentages (or confirm the proposal).
- If they change: edit `LEVELS` and the expected factors in `tests/scenarios/difficulty_enemy_hp.json` (110 / 125 / 90) and the note in `.okf/gameplay/character-rules.md` ("Enemy max HP by level"). Easy and Balanced must keep the same HP % as any other level with the same to-hit bonus (`difficulty.hp_percent` asserts it), and Balanced must stay 0 (no SPL at that level).

## Done when
`LEVELS` holds the user's values and `difficulty_enemy_hp` passes with them.

## Result (user, 2026-12-11)
The user confirmed the values already in `tools/difficulty.py` `LEVELS`; nothing changes. The user wants more of the difficulty at Hard and Hideous to come from smarter enemies rather than more HP (see [difficulty-smarter-enemies-more](/tasks/difficulty-smarter-enemies-more.md)).
