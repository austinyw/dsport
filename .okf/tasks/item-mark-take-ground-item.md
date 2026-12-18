---
type: task
title: 'Scripts that remove a dropped item leave the pile behind (DestroySelf of an item place mark)'
description: 'An item a script CLONEs onto the ground and later destroys by name (ActionOverride("DS1397",DestroySelf()), DS2 3016/3017/30050) only removes its invisible place mark D1I<oid>; the ITM stays in the ground pile.'
status: draft
task_state: proposed
priority: 5
size: S
parent: ds2-item-clone-potion-delivery
depends_on: []
touches: [tools/translate/actions.py, tools/actors.py]
tags: [translation, items]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T19:00:00Z
---

# Scripts that remove a dropped item leave the pile behind

## Context
- [ds2-item-clone-potion-delivery](/tasks/ds2-item-clone-potion-delivery.md) lays a script-created item on the ground through helper `D1I<oid>`. When a script names `"DS<oid>"`, the helper stays as an invisible place mark (`DSIMARK`): 1254, 1397 in DS1; 1604, 1611, 2203, 3016, 3017, 3212, 5500, 30001, 30003, 30027, 30042, 30050 in DS2 (build log "kept as place marks").
- `ActionOverride("DS<oid>",DestroySelf())` (DS1 DS97.baf: creature 97 eats the bag of sand 1397; DS2 S0090707.d 3016/3017; S09607F2.d 30050) removes only the mark. The item stays in the pile and can still be taken. Before, the creature that stood in for the item went away and nothing could be taken.
- Also: a player who picks up the item leaves the mark behind, so `Exists`/`Range` on it still sees the item there.

## Approach
1. For a mark, map DestroySelf of an item object to removing that item from the pile at the mark (for example the mark picks the item back up from its own pile before it goes, or a `DestroyItem` on the area's pile container).
2. Make the mark go when the pile no longer holds the item (a detector like the PICKUP piles' `!Contains`).

## Justification
A quest object a script consumes (bag of sand, teeth, skull) would otherwise be taken twice.

## Done when
A scenario has creature 97 consume the bag of sand and finds no DI01397 left on the ground; and a mark goes when its item is picked up.
