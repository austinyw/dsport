---
type: task
title: 'Combat ends almost instantly: no pacing a human can follow'
description: 'User play-test (2026-12-01): a fight ended almost instantly. Find why (round length, game speed, damage/HP, instant deaths) and give combat a pace a human can play.'
status: draft
task_state: in-progress
priority: 1
size: M
depends_on: []
touches: [tools/build_game.py, tools/rules.py, tests/scenarios/]
tags: [combat, rules, bug]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T06:00:00Z
---

# Combat ends almost instantly: no pacing a human can follow

## Goal
Fights last several rounds at GemRB's normal pace, so a player can see what happens and react (pause, change targets).

## Context
- User, 2026-12-01: "the combat ended almost instantaneously. if there are no small delays between actions, humans won't be able to play the game."
- Check, with the harness's combat events and timing ([harness-combat-outcomes](/tasks/harness-combat-outcomes.md)):
  1. Real time per round: is the game running faster than 1x (cfg, `DebugMode`, a speed setting, a GemRB "always run"/timing option)?
  2. Round count: do enemies die in one hit (HP from DS records too low, damage too high, an instant-death effect, a script that kills or removes them)?
  3. Does the fight end by script (a FIGHT/REQUEST that ends combat early) rather than by deaths?
- Which fight: probably the first arena fight from the pen; ask the user if the run does not show it.
- `hostile_turn` already passes, so its expectations do not catch this: add a minimum duration/round count.

## Done when
The cause is known and fixed, and a scenario asserts that a sample fight lasts at least N rounds at 1x speed.
