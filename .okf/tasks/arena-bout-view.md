---
type: task
title: 'Arena bout: the view on Celgor shows only fog'
description: 'REQUEST 14 centres the view on Celgor, but the arena is unexplored from the pen: the screen is black during the bout.'
status: draft
task_state: open
priority: 1
size: S
depends_on: [/tasks/arena-bout-request.md]
touches: [tools/translate/actions.py, tests/scenarios/arena_opening.json]
tags: [translator, combat, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T01:00:00Z
---

# Arena bout: the view on Celgor shows only fog

## Goal
The player can watch the bout ("Stand back and watch the battle"): the arena around Celgor is visible while he fights.

## Context
- [Arena bout](/tasks/arena-bout-request.md): `MoveViewObject("DS296",0)` works, but the party in the pen has not explored the arena, so the `bout` shot of `arena_opening` is black.
- Check first how DS1 shows areas (does it have fog of war at all?) and whether the port already decides fog elsewhere. Candidates: `Explore()` for the arena area, or a visual range/reveal around Celgor for the bout.

## Done when
The `bout` shot of `arena_opening` shows Celgor and the rampager.

## Depends on
- [Arena bout](/tasks/arena-bout-request.md)
