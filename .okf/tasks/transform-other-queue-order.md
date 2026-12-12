---
type: task
title: 'TRANSFORM of another object races the response''s later actions on the new creature'
description: 'A TRANSFORM of an object other than the sender (and every TRANSFORM in a dialog) queues the creation on that object; the sender''s later actions on the new creature in the same response can run before it exists (DS1 G1790001: 227/230/247 -> 111, then ActionOverride("DS111",Attack(Player1))).'
status: draft
task_state: proposed
parent: transform-queue-order
priority: 6
size: M
touches: [tools/translate/actions.py]
tags: [translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# TRANSFORM of another object races the response's later actions on the new creature

**Opened (agent, 2026-12-12):** found in [transform-queue-order](/tasks/transform-queue-order.md).

## Found
- `ActionOverride("DS227",CreateCreatureObjectOffset(...))` run by another sender is queued on 227
  (`HandleActionOverride`: `ReleaseCurrentAction` + `AddAction`), and runs when 227 next processes its queue; the
  sender goes on with `ActionOverride("DS111",Attack(Player1))`, which fails while 111 does not exist.
- Scan of the Stage A dialogs (2026-12-12): DO blocks with an action on the new object after the TRANSFORM, 68
  distinct (dialog, transformed object, new object) triples in DS1 (G1790 227/230/247 -> 111, G0590 322..325 -> 248,
  S053F 156 -> 277, ...) and 66 in DS2 (G1080 280 -> 224, G0400 445 -> 139, S0301 146 -> 4, ...). Not verified in game
  whether the other actor's queue runs before the sender's next action within the same tick.

## Do
- Check in a scenario whether the later action finds the new creature; if not, create it from the sender with an
  offset at the transformed object (e.g. `CreateCreatureObjectOffset(<cre>,"DS227",[0.0])`, keeping the per-instance
  expansion) or another form that keeps the order.

## Done when
A harness scenario shows an action after a dialog TRANSFORM of another object taking effect on the new creature.
