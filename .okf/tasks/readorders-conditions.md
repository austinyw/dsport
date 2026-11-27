---
type: task
title: 'READORDERS conditions'
description: 'Translate READORDERS(obj) tests (an object''s current DS orders), now that the object registers resolve.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/other-object-register.md]
touches: [tools/translate/core.py]
tags: [translator, objects]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T20:20:00Z
---

# READORDERS conditions

## Goal
Translate the 71 READORDERS TODOs (`READORDERS(gname[12]) == 11`, `v = READORDERS(..)`).

## Context
Found while closing [The "other" object register](/tasks/other-object-register.md): the object (gname[12] after SET_OTHER) now resolves, but READORDERS itself has no mapping. GPL 195 (the move box at 112,13 in D1RG1E) tests it after `SET_OTHER`, so the castle regions D1RG1C/1D stay unreachable (`tools/reach.py`). Read [Translator internals](/translation/translator-internals.md) (object registers) first.

## Approach
Find what the order codes mean (ref/opends gpl-vm, DSUN.EXE orders table; 11 is the most tested value) and which orders the port sets (SET_ORDERS / REQUEST codes). Map an order test to a script variable the port writes when it gives that order, or to a GemRB trigger if one matches; a constant when the orders never change in the port.

## Done when
READORDERS TODOs drop; D1RG1C/1D become reachable in `tools/reach.py`, or the reason they cannot is written here; a scenario covers one case.

## Depends on
- [The "other" object register](/tasks/other-object-register.md) (done).

## Result (2026-11-27)
- Order kinds (ref/opends gpl-vm): FLEE 1, FETCH 10, FOLLOW 11, GO 13, GOXY 15, HUNT 18 (`core.ORDER_KIND`). `READORDERS(obj) op c` → a test of the global `OR<oid>` (`core.orders_formula`, `order_var`, `order_set` for the order actions). Nothing writes it yet, so it reads 0 ("no orders"), which is what DS sees until the party gives an order; writing it with FOLLOW/GO/FLEE is [Movement orders](/tasks/movement-orders.md).
- READORDERS TODOs 71 → 13 (gname[6] in dialogs of a computed owner, gname[12] set from the engine in GPL 77, one SET). The bodies the tests used to skip are now translated, so all TODOs went 7,540 → 7,744 (their own inner TODOs) and 77 new script dialogs.
- D1RG1C/1D stay unreachable: the castle is not entered through the order tests but through a script-dialog TELEPORT to a destination set before the dialog ([Teleports to destinations set before a dialog](/tasks/computed-teleport-destinations.md)).
- Scenario `read_orders` (Mow, D1RG27: OR25 = 11 opens the follower branch, unreachable before).
- `usewith_creature` is flaky, not broken by this: G00503A3's greeting picks s8 by `RandomNum(4,3)`; on that branch GemRB runs other transitions than the harness predicts ("trace var mismatch") and the prisoner is freed by "Goodbye", so the pot cannot be used afterwards (3 of 4 runs took it; all relevant sources are identical to the HEAD build). Noted in resume.md.
