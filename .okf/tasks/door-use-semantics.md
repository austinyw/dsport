---
type: task
title: 'Using doors'
description: 'DS door use (locked, stuck, secret messages) and doors that host USE/LOOK/USEWITH handlers move to IE doors.'
status: draft
task_state: open
priority: 2
size: M
depends_on: [/tasks/are-door-entries.md]
touches: [tools/translate/bafbuild.py, tools/actors.py, tools/build_game.py, tests/scenarios/usewith_object.json]
tags: [doors, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T00:00:00Z
---

# Using doors

## Goal
Clicking a DS door behaves as in DS1: it toggles unless stuck or locked ("THE DOOR IS LOCKED", "THE DOOR WON'T OPEN"); a secret door says "THERE'S A SECRET DOOR!" once. Doors that are actors today (they host USE/LOOK/USEWITH handlers, e.g. 2151/2152 with dialog G1380362) keep their handlers but no longer draw their own sprite over the door tiles. This also unblocks the 102 SET_DOOR TODOs on such doors (2145, 2155, 2141, 2143, 2151, ...), which `Ctx.door` cannot resolve while they are actors.

## Context
- [Object triggers](/translation/object-triggers.md) (USEWITH on doors), [Click interaction model](/decisions/click-interaction-model.md).
- DS use order: the door moves first, then the object's use trigger runs (`039D:0319`).

## Done when
`usewith_object` still passes with 2151 as an IE door, and a scenario clicks a locked door and gets the locked message.

## Depends on
- [ARE door entries](/tasks/are-door-entries.md)
