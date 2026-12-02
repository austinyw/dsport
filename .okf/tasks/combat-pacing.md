---
type: task
title: 'Combat ends almost instantly: no pacing a human can follow'
description: 'User play-test (2026-12-01): a fight ended almost instantly. Find why (round length, game speed, damage/HP, instant deaths) and give combat a pace a human can play.'
status: draft
task_state: done
priority: 1
size: M
depends_on: []
touches: [tools/build_game.py, tools/actors.py, tools/pregens.py, tools/ie/formats.py, tools/vendor/ds1_parsers.py, tests/scenarios/]
tags: [combat, rules, bug]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T06:00:00Z
---

# Combat ends almost instantly: no pacing a human can follow

## Goal
Fights last several rounds at GemRB's normal pace, so a player can see what happens and react (pause, change targets).

**Result (2026-12-01):** the game speed was normal (6 s rounds); the numbers were wrong, three ways. (1) Every creature had the demo template's Luck (monsters 3, PCs 1): +3 on each attack roll and damage die; now 0. (2) GemRB's default difficulty is Hard (+50% enemy damage); the build sets `Suppress Extra Difficulty Damage`. (3) The DS AC byte is signed: 7 monsters with negative AC had AC 251-254 and were always hit. The first arena bout went from about 9 s (Celgor dead in round 1) to 28-50 s; scenario `bout_pacing` asserts the bout is still on after one round and the rampager swings at least 4 times (two rounds); a fixed "still on after two rounds" failed one run in three (a hit plus a critical), and GemRB has no RNG seed. With Luck 0 the rampager (THAC0 7) hit Celgor (AC -9) 2 of 17 times (8 of 10 with Luck 3). Pregens and DSBASE have Luck 0; only harness party 0 (the raw demo `protagon.cre`, harness-only) keeps its Luck 1. Details: [Character rules](/gameplay/character-rules.md), "Combat numbers". Follow-ups: [arena-bout-sligs](/tasks/arena-bout-sligs.md), [creature-spellcasting](/tasks/creature-spellcasting.md), [strength-bonus-table](/tasks/strength-bonus-table.md). The user's own fight was not identified (probably this bout or the first arena fight); a play-test will show whether the pace now feels right.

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
