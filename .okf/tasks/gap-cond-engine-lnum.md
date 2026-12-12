---
type: task
title: 'DS1 translation gap: conditions on lnum values the engine computed (117 sites)'
description: 'Conditions on a local the DS engine fills itself (GET_ results, REQUEST returns) are skipped (80) or assumed true (37); find which commands set them and test them where GemRB has the same value.'
status: draft
task_state: done
verify: [range_local_var, talk_range_guard, range_mirror_leave, register_owner_dialog]
priority: 5
size: M
depends_on: []
touches: [tools/translate/core.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T07:30:00Z
---

# DS1 gap: conditions on engine-computed lnum

**Opened (agent, 2026-12-04):** from [todo-burndown-metric](/tasks/todo-burndown-metric.md). Counts at main adf7398.

## Context
- Group `condition: lnum[N] holds a value the engine computed`: 117 sites. `IF(N)` body skipped 57 (rgn02 D1RG0203.baf `GPL80@0x05b8`), `IF(N)` assumed true 34 (rgn03 G0700001 `70@0x0332`), `IFCOMPARE` body skipped 23 (rgn28 info point 1370 `GPL124@0x0934`).
- The translator does not know which statement filled the local; most are probably a few commands (a GET_ or REQUEST result written into lnum just before).

## Approach
1. For each site, find the assignment that feeds the local (same handler, earlier offset) and tally the commands.
2. Translate the top one or two as the IE trigger that reads the same value directly, instead of the variable.
3. A scenario for one site per translated command.

## Done when
The tally is in this task, the top command is translated (group before/after count in the result line), its scenario and `harness.py --all` pass.

## Tally (DS1, 2026-12-12, at fork 9457cfe5)
142 unique sites (391 todo lines) in the group `lnum[N] holds a value the engine computed`, fed by (last assignment to the local before the site, `extract/ds1/gpl` listings): RANGE 32, RAND 24, `obj_special(0x27).86` 18, a gnum 11, a gname register 9, GETPARTY 6, `obj_special(0x25).95` 5, READORDERS 4, GET_STATUS 4, sums of locals/flags 8, `obj_special(0x26).71.40` 3, SEARCH 2, GIVE 2, other fields/arithmetic 14.

## Result
**Result (agent, 2026-12-12):** RANGE and READORDERS translated: `core.call_var_set` (in `do_set` of bafbuild and dlgbuild; `actions._addsub` forgets it) keeps the call when its arguments are fixed (constants, names, gname[5|6|7]), and `core.call_var_formula` turns a later `v op c` on the still-OPAQUE local into the same test on the call (`range_formula` / `orders_formula`). Group: 142 → 125 unique sites, 391 → 380 todo lines; RANGE 32 → 16, READORDERS 4 → 0. Churrr (G1160025, GPL 116@0x0163) now greets by Mikquetzl's presence: `InMyArea("DS10")` in the state trigger, where main opened 'Welcome, brave defeaters of the vile Mikquetzl!' with Mikquetzl alive. Scenario `range_local_var` (`--prove`: main FAIL, this build PASS). Left as proposed follow-ups: [gap-cond-lnum-range-global-obj](/tasks/gap-cond-lnum-range-global-obj.md) (RANGE to `NUMTONAME(gnum[n])`, 16), [gap-cond-lnum-rand](/tasks/gap-cond-lnum-rand.md) (RAND, 24).
