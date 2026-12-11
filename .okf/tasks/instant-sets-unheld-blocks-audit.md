---
type: task
title: 'Audit the Continue() blocks queue_holds leaves alone (shared resets, ArmSets, handler dispatch)'
description: 'GemRB runs an instant action at once on an empty queue; queue_holds only covers side/prefix blocks within one blocks_baf call. Check whether the shared-resets entry, ArmSets blocks or other units can change a variable a later block of the same script pass tests.'
status: draft
task_state: proposed
parent: init-queue-lost-on-arrival
priority: 3
size: S
depends_on: []
touches: [tools/translate/bafbuild.py]
tags: [translation]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T05:00:00Z
---

# Audit the unheld Continue() blocks

**Found (agent, 2026-12-11)** in [init-queue-lost-on-arrival](/tasks/init-queue-lost-on-arrival.md).

## What
`Scriptable::AddAction` runs an `instant.ids` action (SetGlobal, SetGlobalTimer, SetGlobalRandom, ChangeEnemyAlly, ...) at once when the queue is empty, so a `Continue()` block's sets can be seen by the blocks below in the same pass. `bafbuild.queue_holds` puts `NoAction()` first only in side/prefix blocks whose sets a later block of the same `blocks_baf` call reads. Not checked: the shared-resets entry block (`units_baf.start`), ArmSets arm blocks (their arms then land in the init tick, not "one tick later" as the docs say), handler arm blocks above a dispatch script, other units of the same script, and instant actions other than the three set actions.

## Approach
Scan the built BAFs: for each `Continue()` block, the variables its instant actions write vs. the conditions of every block below it in the script; list real overlaps, then hold or document each.

## Justification
The D1RG1E init lost its spawn for this reason; the same pattern elsewhere would silently skip translated GPL bodies.
