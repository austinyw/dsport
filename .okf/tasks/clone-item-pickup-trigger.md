---
type: task
title: 'PICKUP handlers of items a script drops (CLONE then CREATE_PICKUP_TRIGGER)'
description: 'DS1 GPL 41@0x03dc CLONEs the horn 30113 at (43, 71), then registers its PICKUP handler; PICKUP detectors exist only for ARE piles (rgn2area.pickup_ids), not for the ground pile a D1I helper drops.'
status: draft
task_state: proposed
priority: 5
size: S
parent: ds2-item-clone-potion-delivery
depends_on: []
touches: [tools/translate/bafbuild.py]
tags: [translation, items, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T19:00:00Z
---

# PICKUP handlers of items a script drops

## Context
- Since [ds2-item-clone-potion-delivery](/tasks/ds2-item-clone-potion-delivery.md), an item a script CLONEs away from the player lies in a ground pile that GemRB makes when it is dropped (helper `D1I<oid>`, `DropInventory`).
- PICKUP triggers are detected on the ARE piles `PK<oid>_<k>` the region places ("Items on the ground and PICKUP handlers" in item-conversion.md). A pile made at runtime has no such name, so a handler registered after the CLONE (DS1 GPL 41@0x03ea `CREATE_PICKUP_TRIGGER(39, 41, name(-30113))`) never runs.

## Approach
1. List the CREATE_PICKUP_TRIGGER registrations whose item only a CLONE makes, in both games.
2. Detect the pickup another way (for example `PartyHasItem` rising while the trigger is armed), and run the handler.

## Justification
Picking up the horn (and any other dropped quest item with a PICKUP handler) should advance its story the way the placed piles do.

## Done when
A scenario takes the horn 30113 after GPL 41 drops it and finds the handler's effects.
