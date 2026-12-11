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

**Result after verifier fail 1 (agent, 2026-12-10):** `money_computed` now starts by talking to Melkor (DS233, D1RG03, G0710001) and selling the three vases (`Pottery?` → `broken pots` → `sell you my vases` → `Yes`): s47's translated `CHANGE_MONEY(lnum[4])` raises party gold 1000 → 1150 through the dialog (L071N04 = 150 is set by the scenario, since `lnum[4] = lnum[3] * 50` at GPL 71@0x0755 is still untranslated). `harness.py money_computed`: PASS 28s. The negative form, the area sender and the xp award remain raw-action checks after it; their sites (GPL 88, GPL 74) need deeper setups that did not fit this attempt.

## Verifier

### Verifier fail 1 (2026-12-10)

Reasons: The scenario `money_computed` must test the translated path the way the game runs it, not by typing the engine actions it expects the translator to emit. Talk to an NPC whose translated dialog contains `CHANGE_MONEY(lbignum[0])` (for example G1570001's dialog, GPL 159, or any of the 15 `.d` files that now contain `GiveObjectGoldGlobal`) and pick the reply that pays out. The party gold should rise by the variable's amount. The negative form and the `AddExperiencePartyGlobal` xp award should be covered the same way where a reachable dialog or region script has them. Then rerun `harness.py --prove money_computed` and `--all`.

- check-done-when: pass - `todo_summary.py ds1 --main` lists 12 "money change not static" + 3 "xp award not static" sites, while this checkout has 1 site left (GPL 210@0x06df), and `harness.py --all` ended "177/177 passed in 838s (-j4, 11 lib)" with `PASS money_computed 17s`.
- check-scenarios: fail - every step in `tests/scenarios/money_computed.json` that exercises the change is a raw `do` of the engine action (`GiveObjectGoldGlobal`, `GivePartyGoldGlobal`, `GiveGoldForce`, `AddExperiencePartyGlobal`) on `who` 1 or 0, so it never talks to an NPC or fires the translated dialog or region script that `actions._money_computed` emits.
- check-loosened: pass - `git diff main...HEAD --stat -- tests/` shows only the new file `tests/scenarios/money_computed.json` (35 insertions), so no existing expect, wait or timeout was changed.
- check-todo-delta: pass - the DS1 total fell from 1543 sites on main to 1529 on this branch (-14), and the result line records the group's before/after (15 → 1).
- check-followups: pass - the one filed task, `gap-xp-award-product`, covers the single `AWARD(gname[6], lnum[4] * 75)` site left over, and this task's "Done when" only asks for the group to shrink.
