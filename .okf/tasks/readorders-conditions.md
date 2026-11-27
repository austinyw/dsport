---
type: task
title: 'READORDERS conditions'
description: 'Translate READORDERS(obj) tests (an object''s current DS orders), now that the object registers resolve.'
status: draft
task_state: open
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
