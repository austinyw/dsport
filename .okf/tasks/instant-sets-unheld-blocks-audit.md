---
type: task
title: 'Audit the Continue() blocks queue_holds leaves alone (shared resets, ArmSets, handler dispatch)'
description: 'GemRB runs an instant action at once on an empty queue; queue_holds only covers side/prefix blocks within one blocks_baf call. Check whether the shared-resets entry, ArmSets blocks or other units can change a variable a later block of the same script pass tests.'
status: draft
task_state: done
verify: [range_mirror, range_mirror_leave, range_creature_pair]
parent: init-queue-lost-on-arrival
priority: 3
size: S
depends_on: []
touches: [tools/translate/bafbuild.py, tools/audit_instant_sets.py]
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

## Result
Result (2026-12-12): one fragile spot, fixed; the rest documented. `tools/audit_instant_sets.py` lists every `Continue()` block whose leading instant actions (instant.ids: the set actions, StartTimer, ChangeEnemyAlly/Specifics, DayNight) write what a block below tests. Main's DS1 + DS2 Stage A had 1,028 writing blocks with a hit inside their own unit (same `//` section, ignoring `instances.py` bit blocks) after dropping pairs whose `Global()` literals exclude each other. None of them is a shared-resets entry, ArmSets or init block. 795 are hand-made `DSPI*` psionic-check cascades that rely on the instant set (DSCOMBAT in gemrb/baf has the same kind): GemRB `Stop()`s the queue at a pass's first matching block (`GameScript.cpp:1897-1928`), so these are reliable (now in gemrb-facts). 100 are `DSCX_*`/`DSCY_*` dialog-cell blocks, which are exclusive through `Exists`. The remaining 133 are RANGE mirror `Die()` blocks. The first range's IncrementGlobal is queued, so a second range's Die block queues its `SetGlobal(LOCALS 0)` and the far block could take the copy off twice. Fix: the far block now tests `!Die()` too (`mirror_blocks`). Hits across units are harmless: an init path's last block ends the pass before any handler below it, and arm/IX blocks sit at the top and run a pass after their bit is set. That also means ArmSets arms still land one pass after the init, as the docs say. After the fix, the audit (it also skips pairs with opposite non-variable triggers such as `Die()`/`!Die()` or `Exists`/`!Exists`) leaves only the 795 `DSPI*` blocks. Details are in translator-internals "Side blocks".
