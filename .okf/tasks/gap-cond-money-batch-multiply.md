---
type: task
title: 'Translation gap: DS2 potion price multiplied for a batch (LONG*= on a price variable, GPL 229)'
description: 'GPL 229 sets the potion price lbignum[0] to a constant, then LONG*=(lbignum[0], 5) for a batch; LONG*= has no mapping, so the price global is never multiplied and the money test gname[10] < lbignum[0] (229@0x13e0) stays assumed true.'
status: draft
task_state: in-progress
priority: 4
size: S
parent: gap-cond-money-runtime-var
depends_on: []
touches: [tools/translate/core.py, tools/translate/actions.py, tests/scenarios]
tags: [translation, ds2, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T17:00:00Z
---

# Gap: batch price multiply (GPL 229)

**Opened (agent, 2026-12-11):** left over by [gap-cond-money-runtime-var](/tasks/gap-cond-money-runtime-var.md), which handled GPL 54 and 230.

## Context
- GPL 229@0x11ad: `lbignum[0]` = 36000/30000/24000/6000/18000 per potion; @0x1511 `IF ASK_YES_NO: LONG *=(lbignum[0], 5)` (a batch of 5); @0x13d8 `gname[10] < lbignum[0]`; @0x1461 `CHANGE_MONEY(lbignum[0] * -1)`.
- `LONG*=` has no mapping (todo `GPL 229@0x1511 LONG*=(lbignum[0], 5) -- no mapping for LONG*=`), so the global keeps the single price and `scan_var_values` drops the variable (non-constant write).

## Approach
1. Map `*= c` on a variable with a known value set (`VAR_VALUES`) as one `IF Global(v,x) -> SetGlobal(v,x*c)` per value (BAF) or a dialog split per value; or, simpler, when the path knows the value, `SetGlobal(v, x*c)`.
2. Let `scan_var_values` add `x*c` once for such a step (only after a constant SET in the same handler), so the money test gets its value set.

## Justification
A batch of 5 potions costs up to 180,000; today the test is assumed true and the batch can be bought with too little money (and the charge is the single price).

## Done when
229@0x13e0 and 229@0x1511 leave the todo reports, a DS2 scenario covers a batch, and `harness.py --all --ds2` passes.
