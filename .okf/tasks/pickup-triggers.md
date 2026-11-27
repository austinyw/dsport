---
type: task
title: 'PICKUP triggers'
description: 'Map DS PICKUP handlers (8 registrations, 7 TODO) once items exist on the ground.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/item-itm-conversion.md]
touches: [tools/translate/bafbuild.py, tools/rgn2area.py, tools/ie/formats.py, tools/build_game.py]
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

**Result (2026-11-26):** the 7 PICKUP objects with an ITM are ARE ground piles `PK<oid>_<k>` (native GemRB piles; sprites left out of the background); the area script detects a pile losing its item (`!Contains`), or the party first having an item that is not on the map (`PartyHasItem`), and runs the handler. PICKUP TODOs 7 -> 0. Scenarios pickup_pile (El's Ring: GF490/GF488) and pickup_given (Horn: GF200). Notes in [Item conversion](/conversion/item-conversion.md). Not done: other world items are still background art; Elder's Bowl's handler addresses the bowl as an actor (DS1309), which no longer exists.

## Approach
Place pickable world items as ARE ground items or containers; fire the handler from the area script with `PartyHasItem` edge detection (a flag set once).

## Done when
A scenario picks up such an item and sees the handler effect.

## Depends on
- [Convert DS items to ITM with icons](/tasks/item-itm-conversion.md)
