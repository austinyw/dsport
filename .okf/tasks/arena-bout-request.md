---
type: task
title: 'Arena bout (REQUEST 14)'
description: 'Translate the arena bout with Celgor (REQUEST 14, GPL 2, region 42): clone the fighters, set allegiances, start the fight.'
status: draft
task_state: done
priority: 3
size: M
depends_on: []
touches: [tools/translate/actions.py, tools/translate/dlgbuild.py, tools/translate/bafbuild.py, tools/translate/driver.py, tests/scenarios/arena_opening.json, tests/scenarios/area_init.json]
tags: [translator, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T01:00:00Z
---

# Arena bout (REQUEST 14)

## Goal
The one ARENA_BOUT TODO (GPL 2, region 42 = D1RG2A) starts the bout: Celgor and the other fighters appear and fight the party.

Result (2026-11-28): done. The announcer's first dialog ends at the bout: Celgor (ALLY) and the rampager and two of 269 (ENEMY) appear in the arena and fight each other; script dialogs wait while `DSBOUT` = 1, and once one side is dead "Step forward" follows (S002C980). `arena_opening` covers it (19/19); details in [translator internals](/translation/translator-internals.md) and [allegiance](/gameplay/allegiance-hostility.md). Not done: Celgor's Dex 25 / AC -9 ([task](/tasks/arena-celgor-stats.md)); the view on Celgor was black fog (fixed: [task](/tasks/arena-bout-view.md)). The user's "party won't move after Jora's lines" report is not reproduced in the harness (it moves the party after the bout); needs a check in play.

## Context
- Split off [Remaining REQUEST codes](/tasks/request-codes.md).
- dsun-exe-reference REQUEST table, code 14: around the active member at cell (x, y): CLONE OJFF 296 (Celgor) at (x − 3, y + 18) (allegiance 1, Dexterity 25, AC −9), 171 (the rampager) at (x + 3, y + 18), 269 twice at (x + 3, y + 16) and (x + 3, y + 20); the party's allegiance = 4; view centred on Celgor; FIGHT at his cell. The script goes on when the fight is over.
- Scenario `arena_opening` covers the arena start; [Fight / combat start](/tasks/fight-combat-start.md).

- User, 2026-11-27: on a new game, after Jora's opening lines ("This day the mage Celgor will battle a fearsome rampager... Stand back and...") clicks don't move the party at all, so the rest of the arena can't be reached. Probably the missing bout: the party waits in the pen for a fight that never starts. Not checked yet. Check how the pen gate and the bout's resume point behave.

## Approach
Emit the creations (`CreateCreatureObjectOffset` relative to the active member, or constant points when the cell is static), `ChangeEnemyAlly` for the sides, and let DSCOMBAT start the fight. "The script goes on after it" needs a wait on the fighters being dead (a resume point, as bafbuild's `cut`).

## Done when
A scenario starts the bout and sees Celgor and the rampager hostile in the arena.

## Depends on
- Nothing: this task can start now.
