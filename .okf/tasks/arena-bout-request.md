---
type: task
title: 'Arena bout (REQUEST 14)'
description: 'Translate the arena bout with Celgor (REQUEST 14, GPL 2, region 42): clone the fighters, set allegiances, start the fight.'
status: draft
task_state: open
priority: 3
size: M
depends_on: []
touches: [tools/translate/actions.py]
tags: [translator, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T01:00:00Z
---

# Arena bout (REQUEST 14)

## Goal
The one ARENA_BOUT TODO (GPL 2, region 42 = D1RG2A) starts the bout: Celgor and the other fighters appear and fight the party.

## Context
- Split off [Remaining REQUEST codes](/tasks/request-codes.md).
- dsun-exe-reference REQUEST table, code 14: around the active member at cell (x, y): CLONE OJFF 296 (Celgor) at (x − 3, y + 18) (allegiance 1, Dexterity 25, AC −9), 171 (the rampager) at (x + 3, y + 18), 269 twice at (x + 3, y + 16) and (x + 3, y + 20); the party's allegiance = 4; view centred on Celgor; FIGHT at his cell. The script goes on when the fight is over.
- Scenario `arena_opening` covers the arena start; [Fight / combat start](/tasks/fight-combat-start.md).

## Approach
Emit the creations (`CreateCreatureObjectOffset` relative to the active member, or constant points when the cell is static), `ChangeEnemyAlly` for the sides, and let DSCOMBAT start the fight. "The script goes on after it" needs a wait on the fighters being dead (a resume point, as bafbuild's `cut`).

## Done when
A scenario starts the bout and sees Celgor and the rampager hostile in the arena.

## Depends on
- Nothing: this task can start now.
