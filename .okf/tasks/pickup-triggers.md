---
type: task
title: 'PICKUP triggers'
description: 'Map DS PICKUP handlers (8 registrations, 7 TODO) once items exist on the ground.'
status: draft
task_state: open
priority: 2
size: M
depends_on: [/tasks/item-itm-conversion.md]
touches: [tools/translate/bafbuild.py, tools/rgn2area.py]
tags: [items, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# PICKUP triggers

## Goal
Handlers registered with CREATE_PICKUP_TRIGGER run when the party picks the object up.

## Approach
Place pickable world items as ARE ground items or containers; fire the handler from the area script with `PartyHasItem` edge detection (a flag set once).

## Done when
A scenario picks up such an item and sees the handler effect.

## Depends on
- [Convert DS items to ITM with icons](/tasks/item-itm-conversion.md)
