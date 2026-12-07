---
type: task
title: 'DS1 translation gap: comparisons on engine registers gname[1]/[2]/[4]/[10] (~140 sites)'
description: 'The biggest uncovered part of `condition: comparison`: tests of the event cell (gname[1]/[2]), the current region (gname[4]) and gname[10] against constants.'
status: draft
task_state: done
priority: 3
size: M
depends_on: []
touches: [tools/translate/core.py, tests/scenarios]
verify: [money_condition]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: conditions on engine registers

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- `condition: comparison` (433 sites) minus the lflag OR chains of [gap-cond-lflag-or-chain](/tasks/gap-cond-lflag-or-chain.md): about 140 sites compare an engine register: gname[1] 41, gname[4] 30, gname[10] 26, gname[2] 16, gname[6] 12 (`==`, `<`, `>`, `>=` a constant, sometimes `lnum - N` or `lbignum`).
- Example: G0690001 `GPL 72@0x015c IF(356)` `gname[1] < 65`, assumed true.
- gname[1]/[2] are the cell of the event (where the party stands / the object was used); gname[4] is the current region, static only where `core.REG_REGION` knows the script runs in one region (translator-internals.md, "Area scripts").

## Approach
1. List the registers and the handler kinds they occur in; find gname[10]'s meaning (`tools/kb.py gname`).
2. Cell tests: map to a GemRB position test on the party (a trigger region or a range to a point) where the cell is the party's; region tests: resolve gname[4] statically in more script kinds (shared scripts called from one region).
3. Leave the rest as TODO with a note.

## Result (agent, 2026-12-06)
- gname[10] is the party's money (translator-internals register list; `CHANGE_MONEY` already maps to Give/TakePartyGold, and DS2 GPL 122 does `CHANGE_MONEY(-1 * gname[10])`). `core._money_cmp` turns `gname[10] op c` with a static `c` into `PartyGoldGT/LT/PartyGold` (trigger.ids 0x404E-0x4050) in BCS and DLG; it applies to DS2 too.
- `todo_summary.py ds1`: 1594 -> 1579 unique sites, `condition: comparison` 402 -> 382 (main's build vs this branch). The constant money tests are gone from the todo reports; 8 unique DS1 sites compare money with a computed value (`gname[10] < lbignum[0]`, `> (0 - lbignum[1])`) and stay TODO.
- Scenario `money_condition`: Ssurran (DS84, D1RG05, G0880001 s4) offers "I'll give you 15,000 for it." only with more than 15,000 gold: with 5,000 the reply is missing, with 20,000 it is there (before, both tests were assumed true).
- Not done here (filed): the event cell gname[1]/[2] without a known GETXY and gname[4] in shared scripts ([gap-cond-event-cell-region](/tasks/gap-cond-event-cell-region.md)); money compared with a computed value ([gap-cond-money-computed](/tasks/gap-cond-money-computed.md)).

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.
