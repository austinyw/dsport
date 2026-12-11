---
type: task
title: 'money_computed: cover the negative CHANGE_MONEY and the AWARD of a variable through their real scripts'
description: 'Replace the raw-action steps for GPL 88 (lbignum * -1), the area sender and GPL 74 (AWARD gnum[16]) with talks or region triggers that run the translated code.'
status: draft
task_state: proposed
parent: gap-money-computed
priority: 7
size: S
depends_on: []
touches: [tests/scenarios/money_computed.json]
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
