---
type: task
title: 'FIGHT: start combat at a cell'
description: 'Translate FIGHT (combat at the precomputed tile) instead of mapping it to Enemy() on the speaker.'
status: draft
task_state: open
priority: 2
size: M
depends_on: []
touches: [tools/translate/actions.py]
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
FIGHT turns the right group hostile at the right place, as DS did (op 0x35 uses the cell GETXY wrote).

## Done when
A scenario triggers a FIGHT encounter and sees hostile creatures attack.

## Depends on
- Nothing: this task can start now.
