---
type: task
title: 'DS1 translation gap: AWARD of a variable times a constant (GPL 210, 1 site)'
description: 'AWARD(gname[6], lnum[4] * 75) in GPL 210@0x06df stays untranslated.'
status: draft
task_state: proposed
parent: gap-money-computed
priority: 7
size: S
depends_on: []
touches: [tools/translate/actions.py]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# DS1 gap: xp award of `lnum[4] * 75`

**Opened (agent, 2026-12-10):** left over from [gap-money-computed](/tasks/gap-money-computed.md), which maps `AWARD(who, var)` to `AddExperiencePartyGlobal(var)`.

## Context
- The last `xp award not static` site: `S210917C` / `S210A976`, GPL 210@0x06df `AWARD(gname[6], (lnum[4] * 75))` (`work/ds1/src/todo/todo_script_dialogs.txt`).
- Justification: one quest's xp reward is lost; the fix is a few lines next to `_money_computed`.

## Approach
1. Build the product in a scratch global: `SetGlobal("DSXP",0)` then `AddGlobals("DSXP","L210N04")` 75 times is too long; better, if `lnum[4]` only takes a few constants in GPL 210 (check the writes), emit the products where it is assigned, or use `GlobalShL`-style doubling (`AddGlobals` of itself) to build ×75 in ~10 actions (75 = 64+8+2+1).
2. `AddExperiencePartyGlobal("DSXP","GLOBAL")`; extend scenario `money_computed`.

## Done when
`xp award not static` is gone from `tools/todo_summary.py ds1` and the scenario passes.
