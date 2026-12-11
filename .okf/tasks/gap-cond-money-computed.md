---
type: task
title: 'Translation gap: party money compared with a computed value (gname[10] < lbignum/lnum)'
description: 'Money tests against a local (`gname[10] < lbignum[0]`, `gname[10] >= lnum[0]`) stay TODO in DS1 (8 unique sites) and DS2 (GPL 122/129/144).'
status: draft
task_state: done
priority: 4
size: S
parent: gap-cond-event-registers
depends_on: []
touches: [tools/translate/core.py, tests/scenarios]
verify: [money_computed_price, money_condition]
tags: [translation, ds1, ds2, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T21:30:00Z
---

# Gap: money compared with a computed value

**Opened (agent, 2026-12-06):** follow-up of [gap-cond-event-registers](/tasks/gap-cond-event-registers.md), which maps `gname[10] op <constant>` to `PartyGoldGT/LT/PartyGold` (`core._money_cmp`).

## Context
- Left in DS1: G0650001 `GPL 65@0x0799 gname[10] < lbignum[0]`, G0840001 / S0845DFF `GPL 84@0x1c6d gname[10] < lnum[0]`, G0880001 `GPL 88@0x0cc9 gname[10] >= lbignum[0]` (the statue price, 25,000 / 18,000 / 15,000 by the haggling path), G141091E `gname[10] > (0 - lbignum[1])`, S024xxxx `GPL 24@0x0cc8 gname[10] < lbignum[0]`.
- DS2: GPL 122@0x1716..0x17ca `gname[10] < lnum[3]`, GPL 129, GPL 144.
- The local is often a constant on each dialog path (G0880001 sets `L088B00` = 25000 in s4), so a static value per path may already exist in env, or the global mirror (`L088B00`) holds it.
- Related: [gap-money-computed](/tasks/gap-money-computed.md) (CHANGE_MONEY of a computed amount).

## Approach
1. Where `static()` knows the local on the path, it is already handled; for the rest, branch on the mirror global's known values (the set of constants assigned to it) and emit `Global(var,v) PartyGoldLT(v)` per value.

## Done when
These sites leave the todo reports, a scenario covers one (Ssurran's 18,000 counter-offer), and `harness.py --all` (and `--all --ds2` if DS2 changes) passes.

## Result (agent, 2026-12-11)
- `core.scan_var_values` (run by `driver.Ctx`) records, per gnum/gbignum/lnum/lbignum, the constants every SET writes (0 always added); any `+=`-style write or non-constant SET drops the variable. `_money_cmp` turns `gname[10] op b(var)` with an unknown path value and at most 8 values into `AND_v(!Global(var,v) | PartyGold..(b at v))`.
- Negation: De Morgan on that AND gives `OR_v(Global & !p)`, 2^n CNF clauses; the first build made GPL 84 (6 values) "condition too big for CNF". `core.exclusive_cases` registers the complement `AND_v(!Global(var,v) | !p_v)` (valid because the variable holds exactly one of the values) in `COMPLEMENT`, and `simplify`'s `not` uses it, also when the AND is part of a bigger conjunction.
- TODOs gone: DS1 G0840001/S0845DFF (GPL 84), G0880001 (GPL 88), G141091E (GPL 141); DS2 G1220001/S238D79E (GPL 122, two sites each), G1280001 (GPL 129). No other todo line changed (diff of `work/ds1|ds2/merged/todo` against main).
- Left: variables also set from `gname[10]` or arithmetic: DS1 GPL 24, 65; DS2 GPL 46/54 (`WORD-=` on gnum[48]), 144, 157, 229, 230 -> [gap-cond-money-runtime-var](/tasks/gap-cond-money-runtime-var.md).
- Scenario `money_computed_price` (proved: main's game FAIL, this build PASS): Ssurran's 18,000 counter-offer, then "Twenty-five thousand for a rock!" reaches menu s24 where the price is no longer static; with 16,000 "It's a deal!" now says "You don't have the money!" (main sold it), with 20,000 it sells.
