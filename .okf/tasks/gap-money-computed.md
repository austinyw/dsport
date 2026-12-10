---
type: task
title: 'DS1 translation gap: CHANGE_MONEY and xp awards of a computed amount (14 sites)'
description: 'CHANGE_MONEY(lbignum/lnum) 11 and computed xp 3.'
status: draft
task_state: done
priority: 6
size: S
depends_on: []
touches: [tools/translate/actions.py, tools/gen_ids.py, gemrb/override/action.ids]
tags: [translation, ds1, todo-gap]
verify: [money_computed]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: computed money and xp

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- `money change not static` 11: `CHANGE_MONEY(lbignum[0])` 8 (G1570001 `159@0x06b2`), `lnum` 2, `lbignum * -1` 1. `xp award not static` 3.
- GemRB has `GivePartyGoldGlobal(var, scope)` / `TakePartyGold`; a mirrored variable can feed the Global form.

## Approach
1. Mirror the lbignum/lnum in a global and use `GivePartyGoldGlobal`; a negative amount needs `TakePartyGold` per constant or a sign branch.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.

## Result
**Result (agent, 2026-12-10):** money/xp gap 15 → 1 unique DS1 sites (main's `work/ds1/src/todo` vs this build; left: `AWARD(gname[6], lnum[4] * 75)`, GPL 210, a product). `CHANGE_MONEY(var)` → `GiveObjectGoldGlobal(var,"GLOBAL",Myself)` + `GivePartyGoldGlobal(var,"GLOBAL")` (new action.ids 411: GemRB's Give*PartyGold* run by an actor caps at that actor's gold, 0 on our CREs); `var * -1` negates into `DSGOLD` first; `AWARD(who, var)` → `AddExperiencePartyGlobal`. Found on the way: every constant `GivePartyGold(n)` in a dialog gave nothing (the same cap); constants now use `GiveGoldForce(n)`. Scenario `money_computed` (actor and area senders, positive, negative, constant, xp): PASS.
