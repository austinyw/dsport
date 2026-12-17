---
type: task
title: 'DS2: the potion batch question quotes "The total would be 0$" (GPL 229@0x14e2)'
description: 'lbignum[1] = lbignum[0] * 5 is computed between the PRINTs of the page that shows it; on the runtime path it is dropped, so the token <L229B01> is 0 while 180,000 is charged.'
status: draft
task_state: proposed
priority: 5
size: S
parent: gap-cond-money-batch-multiply
depends_on: []
touches: [tools/translate/dlgbuild.py, tests/scenarios/ds2_money_batch.json]
tags: [translation, ds2, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T04:30:00Z
---

# DS2: the quoted batch total is 0

**Opened (agent, 2026-12-17):** from [gap-cond-money-batch-multiply](/tasks/gap-cond-money-batch-multiply.md).

## Context
- G2290001 s58 -> s59 (the runtime path): the incoming reply runs `SetTokenGlobal("L229B01",..)`, but `SET(lbignum[1], lbignum[0] * 5)` (0x14e2) is a TODO, so L229B01 stays 0. Pages whose price is known inline the number ("180000$") and are right.
- Tried: `SetGlobal(L229B01,0)` + `AddGlobals` as in `actions.RUNTIME_COPIES`. As the SET sits on the page itself, its actions run with the choice made on that page (trace: `L229B01 0->180000` one step late). Moving them to the incoming reply cannot work either: `AddGlobals` is not in `gemrb/override/instant.ids`, `SetTokenGlobal` is, and a transition holding a queued action is not `IE_DLG_IMMEDIATE`.

## Approach
Split the incoming reply by the price's value set (`VAR_VALUES`): one copy per value with `Global("L229B00","GLOBAL",v)` and `SetGlobal("L229B01","GLOBAL",v*5)` + `SetTokenGlobal`, all instant.

## Justification
The player is asked to agree to a price shown as 0 and then pays up to 180,000.

## Done when
`ds2_money_batch` checks `GemRB.GetToken('L229B01') == '180000'` on the batch question, and 229@0x14e2 leaves the todo reports.
