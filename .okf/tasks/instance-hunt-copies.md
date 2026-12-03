---
type: task
title: 'Name-wide actions: the copies left after the ChangeEnemyAlly dedupe'
description: 'instances.expand_sources still adds ~650,000 DS2 lines (ActionOverride Attack(Player1) 313,338, ChangeEnemyAlly ~360,000) from one FIGHT handler that the translator repeats over ~1,666 blocks of DS433/434/465/467.baf. Shrink the repetition at its source.'
status: draft
task_state: open
priority: 6
size: M
depends_on: [/tasks/ds2-instance-expansion-size.md]
touches: [tools/translate/instances.py, tools/translate/bafbuild.py]
tags: [ds2, build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Name-wide actions: the copies left

**Opened (agent, 2026-12-03):** from [ds2-instance-expansion-size](/tasks/ds2-instance-expansion-size.md), which dropped repeated `ChangeEnemyAlly` lines inside one action list and found that neither a GemRB name-wide action nor a per-placement script can stand in for the copies (by-name objects reach one actor; actors out of sight hibernate and run no script, so `hostile_turn` fails). What is left in DS2 is mostly one FIGHT/HUNT handler of objects 433/434/465/467 (467: 10 placements in one area) that the creature scripts `DS433/DS434/DS465/DS467.baf` repeat in ~1,666 blocks each, every block with the same `ChangeEnemyAlly` x4 objects and `ActionOverride(..,Attack(Player1))` per placement.

## Do
- Find why the handler is written ~1,666 times per script (path forks in the BAF translation of the handler, `bafbuild`) and whether the FIGHT tail can be written once: e.g. the forks set a GLOBAL and one block of the same script runs the name-wide actions (the sender is the same object, so the same area: exact).
- An `ActionOverride(X,Attack(Player1))` repeated in one action list is not idempotent enough to drop blindly (the probe in the parent task also saw repeated `CreateCreature` and `DestroySelf`); keep to exact rewrites.
- DS1 behaviour unchanged: all scenarios pass (`hostile_turn` covers 248's eight placements).
