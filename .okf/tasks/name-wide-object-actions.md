---
type: task
title: 'Name-wide object actions'
description: 'Apply actions on a DS object to every placed copy of it, since DS addresses all copies by one id.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/actors.py, tools/translate/instances.py, tools/build_game.py]
tags: [translator, actors]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T04:00:00Z
---

# Name-wide object actions

## Goal
Result (2026-11-26): done, committed with [FIGHT: start combat at a cell](/tasks/fight-combat-start.md) (found while making `hostile_turn` fight). 80 objects are placed more than once (519 actors); the k-th copy is named `DS<oid>_<k>` and `translate/instances.py` repeats each action whose first argument is `"DS<oid>"` per copy. Details and gaps in [Object triggers](/translation/object-triggers.md).

An action on object N (SET_ALLEGIANCE, MOVE, ...) affects every placed copy of N, as in DS; before this only the first copy (script name `DS<oid>`) reacted.

## Not handled
- Single-line `DO ~...~` actions, triggers (first copy only), CLONEd copies.

## Done when
In `hostile_turn` all copies of the guards turn hostile and fight.
