---
type: task
title: 'Translation gap: DS2 potion price multiplied for a batch (LONG*= on a price variable, GPL 229)'
description: 'GPL 229 sets the potion price lbignum[0] to a constant, then LONG*=(lbignum[0], 5) for a batch; LONG*= has no mapping, so the price global is never multiplied and the money test gname[10] < lbignum[0] (229@0x13e0) stays assumed true.'
status: draft
task_state: done
priority: 4
size: S
parent: gap-cond-money-runtime-var
depends_on: []
touches: [tools/translate/core.py, tools/translate/actions.py, tools/translate/dlgbuild.py, tests/scenarios]
verify: [ds2_money_batch, ds2_money_debt_repay]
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

## Result
**Result (agent, 2026-12-17):** done. `core.batch_factor` names GPL 229@0x1511: `scan_var_values` adds each unit price times 5, and `actions.map_action` multiplies the price (`SetGlobal` when the path knows it, else a copy in `DSGOLD` added four times).

- **Before:** the money test was assumed true, so a batch always ended at "You cannot afford this" (the Justification above guessed the opposite).
- **Order record:** with the test real, the batch path reached two dropped writes, so the player would have paid with nothing ordered. `actions.RUNTIME_COPIES` now maps exactly those: `gnum[113] = lnum[1] * 24` (0x1454) and `gnum[112] = lnum[0]` (0x145c).
- **Todo sites** (`todo_summary.py ds2`): 3522 -> 3520, conditions assumed true 715 -> 714; 229@0x1511 and 229@0x13e0 are gone, none added. `G2290001.d` grows from 412 to 498 states.
- **Scenario** `ds2_money_batch`: refused at 179,999 gold with nothing paid; in a new talk bought at 180,000, leaving 0 gold, GN112 = 1, GN113 = 192. `--prove`: main's game FAIL (1/5), this build PASS (5/5).
- **Suite:** `harness.py --all --ds2` 84/84 passed (2 quarantined scenarios also passed).
- **Not fixed:** the batch question quotes a total of 0$ when the price is a runtime value, though the right price is tested and charged ([ds2-batch-quoted-total](/tasks/ds2-batch-quoted-total.md), proposed); the finished potions are created as creatures, not given ([ds2-item-clone-potion-delivery](/tasks/ds2-item-clone-potion-delivery.md), proposed), and Xarax has no dialog in play until [gap-talk-trigger-unplaced](/tasks/gap-talk-trigger-unplaced.md), so the scenario sets it.

- **Finish refusal 1 answered (2026-12-17):** main merged, both games rebuilt, the scenario names its failures on main in `base_fails`, and it is proven again with the current harness (main FAIL 1/5, this build PASS 5/5).

## Finish

### Finish refusal 1 (2026-12-17)

Reason: REFUSED prove-missing ds2_money_batch gap-cond-money-batch-multiply: merge refused (nothing merged), the suite gate (finish-suite-gate): new scenario ds2_money_batch: its prove entry of 2026-12-17 05:55:06 does not say which build and test driver it ran (written by an older harness.py): run `tools/harness.py --prove ds2_money_batch` in the worktree (after its build), or, for a scenario of behaviour that already worked, add `"covers_existing": "<reason>"` to it
