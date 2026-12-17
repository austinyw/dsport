---
type: task
title: 'Self-TRANSFORM of a multiply placed object still creates behind the response'
description: 'instances.self_create_first leaves a self-TRANSFORM of an object placed more than once as ActionOverride on every instance, so the sender''s new creature appears after the response; DS1 DS67/DS68 -> DS138 then ActionOverride("DS138",Attack(Player1)) finds nothing.'
status: draft
task_state: in-progress
parent: transform-queue-order
priority: 6
size: M
touches: [tools/translate/instances.py]
tags: [translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# Self-TRANSFORM of a multiply placed object still creates behind the response

**Opened (agent, 2026-12-12):** found in [transform-queue-order](/tasks/transform-queue-order.md).

## Found
- `instances.self_create_first` makes a self-TRANSFORM's create plain only when the object is placed once. A
  multiply placed object shares one CRE script, and `ActionOverride("DS67",...)` is repeated for `DS67_2`, ...,
  so a plain create for the sender would create twice for whichever instance runs it (its own name is in the list).
- DS1: `DS67.baf` / `DS68.baf` (both multiply placed) TRANSFORM into 138, then `ChangeEnemyAlly("DS138",...)` and
  `ActionOverride("DS138",Attack(Player1))` in the same response; the attack order finds no 138 yet.

## Do
- Find a form that creates the sender's own copy first without a second copy (e.g. plain create plus the other
  instances' overrides guarded per instance, or move the later actions into 138's script), check DS67/68 in game.

## Done when
A harness scenario shows DS138 attacking Player1 from the DS67/68 response.
