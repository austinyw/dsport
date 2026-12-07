---
type: task
title: 'DS1 translation gap: event-cell (gname[1]/[2]) and region (gname[4]) comparisons without a static value'
description: 'Comparisons of the event cell gname[1]/[2] where no GETXY precedes (talk/use handlers, dialogs) and of the region gname[4] in scripts shared by several regions stay TODO.'
status: draft
task_state: proposed
priority: 3
size: M
parent: gap-cond-event-registers
depends_on: []
touches: [tools/translate/core.py, tools/translate/bafbuild.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T21:30:00Z
---

# DS1 gap: event cell and region comparisons

**Opened (agent, 2026-12-06):** follow-up of [gap-cond-event-registers](/tasks/gap-cond-event-registers.md), which translated the money register (gname[10]) only.

## Context
- `core._pos_cmp` already turns `gname[1|2] op c` into `Exists(<obj>[l.t.r.b])` when a GETXY of a known object came first (`env['getxy']`) and the area geometry is known (`env['_geom']`, BCS only).
- Left: tests with no GETXY before them, where gname[1]/[2] is the cell of the event itself. Examples: G0690001 / DS32.baf `GPL 72@0x015c gname[1] < 65` (+ `@0x016d gname[2] < 60`), D1RG12 info point 30118 `GPL109@0x07db gname[1] > 57`, G1790001 `GPL 173@0x0086 gname[2] < 65`, G2040001 `GPL 197@0x04df gname[2] > 80`. Dialogs have no rectangle triggers (DLG text parser).
- gname[4] tests in scripts run from several regions (G0780105 `GPL 78 gname[4] == 10`, DS238.baf `gname[4] == 34`, G0070001 / DS12.baf `GPL 7@0x006c gname[4] == 14`).

## Approach
1. Find what the engine puts in gname[1]/[2] before a talk/use/LOS handler (DSUN.EXE, yuan-ti `WorldGplHost`): the party's cell, or the handler object's.
2. BCS: if it is the party's cell, bind `_reg_getxy` to `Player1` at handler entry so `_pos_cmp` applies. Dialogs: set a global in the starting script (a per-box flag) or compare against the speaker's area position at start.
3. gname[4]: make per-region copies (as driver does for dialogs, `reads_reg_from(REG_REGION)`) for actor scripts whose object is placed in one region only, or test `AreaCheck("D1RGxx")`, which GemRB evaluates at run time.

## Done when
The gname[1]/[2]/[4] comparison TODOs shrink (before/after `todo_summary.py ds1`), a scenario covers the most common form, and `harness.py --all` passes.
