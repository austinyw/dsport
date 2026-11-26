---
type: task
title: 'FIGHT: start combat at a cell'
description: 'Translate FIGHT (combat at the precomputed tile) instead of mapping it to Enemy() on the speaker.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [gemrb/baf/DSCOMBAT.baf, tools/build_game.py, tools/actors.py, tools/ie/formats.py, tools/translate/bafbuild.py, tests/scenarios/hostile_turn.json]
tags: [translator, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# FIGHT: start combat at a cell

## Goal
Result (2026-11-26): done (one commit with [Name-wide object actions](/tasks/name-wide-object-actions.md)). FIGHT itself still maps to `Enemy()` on the speaker; a generic AI script `DSCOMBAT` (default script slot) attacks the nearest enemy, CREs now have attacks per round, and sight handlers are guarded during combat. `hostile_turn` sees combat start and Player1 lose HP. Details in [Allegiance and hostility](/gameplay/allegiance-hostility.md).

FIGHT turns the right group hostile at the right place, as DS did (op 0x35 uses the cell GETXY wrote).

## Done when
A scenario triggers a FIGHT encounter and sees hostile creatures attack.

## Depends on
- Nothing: this task can start now.
