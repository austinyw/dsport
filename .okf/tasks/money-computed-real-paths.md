---
type: task
title: 'money_computed: cover the negative CHANGE_MONEY and the AWARD of a variable through their real scripts'
description: 'Replace the raw-action steps for GPL 88 (lbignum * -1), the area sender and GPL 74 (AWARD gnum[16]) with talks or region triggers that run the translated code.'
status: draft
task_state: done
parent: gap-money-computed
priority: 7
size: S
depends_on: []
touches: [tests/scenarios/money_computed.json, tests/scenarios/money_computed_price.json, tests/scenarios/award_computed.json]
verify: [money_computed, money_computed_price, award_computed]
tags: [translation, ds1, scenario]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# money_computed: real paths for the negative and xp forms

**Opened (agent, 2026-12-10):** left over from [gap-money-computed](/tasks/gap-money-computed.md). Its verifier asked for every emitted form to be reached the way the game runs it; the positive dialog form (Melkor, G0710001 s47) now is, but the rest of `tests/scenarios/money_computed.json` still types the engine actions with `do`.

## What is still raw
- `CHANGE_MONEY(lbignum[0] * -1)` (GPL 88@0x00aa): the `DSGOLD` negation plus `GiveObjectGoldGlobal` / `GivePartyGoldGlobal`.
- The area sender (a region script running the same pair, `who: 0`).
- `AWARD(32766, gnum[16])` (GPL 74) → `AddExperiencePartyGlobal("GN016","GLOBAL")`.

## Approach
Find who runs GPL 88 and GPL 74 (`work/ds1/src` GPL → dialog/region map), set the globals that gate the reply or trigger, then talk or walk into the region so the translated script fires, and check `PartyGold` / Player1 xp moved by the variable's amount.

## Done when
The scenario has no `do` step for these actions, `harness.py --prove money_computed` and `--all` pass.

**Result (agent, 2026-12-11):** no raw step for the computed forms is left in `money_computed` (only Melkor's real talk and the constant GivePartyGold/GiveGoldForce check). CHANGE_MONEY(lbignum[0] * -1) (GPL 88@0x00aa) now runs through Ssurran's 18,000 deal in `money_computed_price`: 'Goodbye.' (G0880001 s28) logs `DSGOLD 0->-18000` and party gold goes 20,000 -> 2,000 with every member's own gold at 0. AWARD(32766, gnum[16]) runs through the new `award_computed`: Ssovan (DS240, D1RG22, G16000D6) 'Goodbye.' sets GN016 0->500, s128 runs AddExperiencePartyGlobal and resets it 500->0, party xp +500 (asserted 496-500). The area-sender steps were dropped: `Select-String` over `work/ds1` and `work/ds2/src/baf/*.baf` finds 0 GiveObjectGoldGlobal/GivePartyGoldGlobal, so no region script runs that form. First try was the refugees at the D1RG1A fire ring (G0330001 s362, AWARD with no reply), but object 1307's sight trigger has no sensor host (D1RG1A.yaml has only Sensor1356), so DS208 never spawns: filed [fire-ring-1307-sensor](/tasks/fire-ring-1307-sensor.md). All three pass (harness.py, 2026-12-11).
