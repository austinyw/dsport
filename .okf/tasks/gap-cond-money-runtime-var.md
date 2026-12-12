---
type: task
title: 'Translation gap: party money compared with a variable set at runtime (from gname[10] or arithmetic)'
description: 'Money tests against variables that are not constant-only (DS2 GPL 46/54/157/229/230; these were not in the parent task''s list) stay TODO after gap-cond-money-computed.'
status: draft
task_state: done
priority: 4
size: S
parent: gap-cond-money-computed
depends_on: []
touches: [tools/translate/core.py, tests/scenarios]
tags: [translation, ds2, todo-gap]
verify: [ds2_money_debt_repay, money_computed_price]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T05:00:00Z
---

# Gap: money compared with a runtime variable

**Opened (agent, 2026-12-11):** follow-up of [gap-cond-money-computed](/tasks/gap-cond-money-computed.md), which handles variables that only ever hold a few constants (`core.scan_var_values`).

## Context
- DS1: none left; DS1 GPL 24/65 and DS2 GPL 144 were done in the parent task after its verifier fail 1.
- DS2: GPL 46 `gname[10] > gnum[48]` (gnum[48] changed by `WORD-=(gnum[48], lnum[0])` after `lnum[0] = gname[10]`), GPL 54 `> gnum[51]`, GPL 157 `lbignum[0] != gname[10]`, GPL 229/230 `< lbignum[0]`.
- Some may be "money changed since stored" tests (GPL 157: SET at 0x0001 then compare), which IE could express with a stored gold global (`SetGlobal` from `PartyGold` is not an action; would need a counting trick or a new action).

## Approach
1. Classify each site: a value set from `gname[10]` (snapshot), arithmetic on constants (`scan_var_values` already follows a `+=`/`-=` guarded by a compare of the same variable; unguarded steps are not bounded), or a real runtime amount.
2. Handle the cheap classes; leave the rest documented.

## Justification
Each is a shop/bribe price check assumed true today: the party can buy with too little money (as G0880001 sold the statue for 16,000 before).

## Done when
The handled sites leave the todo reports, a scenario covers one, and `harness.py --all` (and `--all --ds2`) passes.

## Result
**Result (agent, 2026-12-11):** done. `core.scan_var_values` now (1) accepts a guarded `+=`/`-=` anywhere at the IF body's own level or in its ELSE part (negated test), and (2) adds `SET(v, arithmetic of one variable u)` as expr(u) per value of u. DS2: GPL 54@0x1ac0 (`gname[10] > gnum[51]`, the loan debt: 0, 200..1300, 13 values) and GPL 230@0x16e5 (`gname[10] < lbignum[0]`, `lnum[5] * 6000`: 12,000..54,000, 7 values) left the todo reports (worktree DS2 build, `work/ds2/merged/todo`). Compared with HEAD's scan on both games' GPLDATA: no variable lost or changed values; DS2 gains 31 variables, DS1 8 (DS1's only money tests were already handled). Scenario `ds2_money_debt_repay` (Alhena, debt 500: no repay reply at 400 gold, offered at 600), `--prove`: main's game FAIL, this build PASS.
- TODO delta (`tools/todo_summary.py`, group condition: comparison, money tests): DS1 1348 -> 1348 sites; DS2 4146 -> 4144 sites (assumed-true conditions 1048 -> 1046).
- Left TODO (real runtime amounts, no cheap class): GPL 46 (haggling, `lnum[0] = gname[10]`, `gnum[48] += gnum[48] / 10 - lnum[0]`), GPL 157 (`lbignum[0] = gname[10]` snapshot then `!=`). GPL 229 (batch `LONG*=`, unmapped) -> [gap-cond-money-batch-multiply](/tasks/gap-cond-money-batch-multiply.md).
- Found: GPL 54's menu-exit local `L054F10` outlives the talk (only the handler chunk 56's locals are reset), so Alhena ends every talk after the first Goodbye; the scenario clears it by hand -> [ds2-talk-locals-persist](/tasks/ds2-talk-locals-persist.md).

## Verifier

### Verifier fail 1 (2026-12-11)

Reasons: Add the before/after `tools/todo_summary.py` site totals to the task's Result line, with the group targeted (condition: comparison, money tests): DS1 1348 -> 1348 and DS2 4146 -> 4144 (assumed-true conditions 1048 -> 1046), as AGENTS.md asks of translator tasks; everything else checked out.

- check-done-when: pass - I ran `harness.py --all` (223/223, exit 0) and `--all --ds2` (61/61, exit 0), and the GPL 54@0x1ac0 and 230@0x16e5 money tests are in main's `work/ds2/merged/todo` but not the worktree's.
- check-scenarios: pass - `ds2_money_debt_repay` talks to DS8 and checks that the translated "money I owe" reply is hidden at 400 gold and offered at 600, and `--prove` gave "main's game FAIL, this build PASS".
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds `tests/scenarios/ds2_money_debt_repay.json`, so no existing expect, wait or timeout changed.
- check-todo-delta: fail - `todo_summary.py` gives DS2 4144 sites here against 4146 on main and DS1 1348 on both, but neither the task's result nor the commit message records these before/after totals, as AGENTS.md and todo-burndown-metric require.
- check-followups: pass - `gap-cond-money-batch-multiply` (GPL 229 `LONG*=`) is a site this task explicitly leaves TODO, and `ds2-talk-locals-persist` is a separate locals bug found while writing the scenario; neither is part of this task's "Done when".
