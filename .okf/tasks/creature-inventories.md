---
type: task
title: 'Creature inventories from RDFF'
description: 'Put the items DS1 creatures carry (RDFF entries 2/4) into their CREs so they can be looted and given.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/item-itm-conversion.md]
touches: [tools/actors.py, tools/ie/formats.py, tests/scenarios/creature_items.json]
tags: [items, cre]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Creature inventories from RDFF

## Goal
Result (2026-11-26): done. 98 creatures carry 479 items in their backpack (unequipped); scenario `creature_items`; all 19 scenarios pass. Details: [Actor conversion](/conversion/actor-conversion.md).

CREs list the DS items each object carries (`vendor/ds1_parsers.py` monster `items`: rdff_id, type, slot).

## Approach
Rebuild the CRE item table and slot table (rows(slottype.2da)-1 words + equipped slot + header) instead of the rabbit template values; unequipped by default (equipping changes combat stats: decide with [Monsters as full CREs](/tasks/monsters-full-cre.md)).

Translated GIVE/TAKE between objects already emit `DestroyItem` by the giver + `GiveItemCreate` to the receiver (`actions._move`), so they stay correct once creatures carry their items; switch to `GiveItem` only if the duplicate risk matters.

## Done when
A scenario kills or inspects a carrying creature and finds the item; scenarios pass.

## Depends on
- [Convert DS items to ITM with icons](/tasks/item-itm-conversion.md)
