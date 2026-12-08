---
type: task
title: 'DS1 translation gap: event-cell (gname[1]/[2]) and region (gname[4]) comparisons without a static value'
description: 'Comparisons of the event cell gname[1]/[2] where no GETXY precedes (talk/use handlers, dialogs) and of the region gname[4] in scripts shared by several regions stay TODO.'
status: draft
task_state: done
verify: [event_cell_seed]
priority: 3
size: M
parent: gap-cond-event-registers
depends_on: []
touches: [tools/translate/bafbuild.py, tests/scenarios/event_cell_seed.json]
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

## Result (Claude, 2026-12-07)
- Engine: before an object, use, look or move handler runs, DSUN.EXE puts the acting member's cell in gname[1]/[2] (yuan-ti `dsun-exe-reference.md`, "Object": `1A0A:0256`, `477E:001B/1D/1F`), so it is the party's cell, not the handler object's.
- `tools/translate/bafbuild.py` `build_units`: every handler starts with `getxy` / `_reg_getxy` = `Player1`, so `core._pos_cmp` gives `Exists(Player1[l.t.r.b])` and cell-relative actions get a position.
- Translator sites (`tools/todo_summary.py`, group: event cell comparisons): DS1 1577 -> 1568 (bodies skipped 373 -> 356), BCS cell TODO lines 89 -> 39 (the rest compare with computed values such as `lnum[0] - 1`); DS2 4449 -> 4403 (bodies skipped 848 -> 800), BCS cell lines 357 -> 166.
- Example: D1RG1202 (info point 30118, GPL 109@0x07db `gname[1] > 57`): on main every use said "If you plant the seed here, it will die"; now the spot (inside the box) asks "Do you plant the seed?". Scenario `event_cell_seed`; `--prove`: main FAIL, this build PASS.
- Suites on this branch: DS1 `--all` 166/166 (harness_aim_creature_walking passed on rerun), DS2 `--all --ds2` 31/31. Gates DS1 15/15, DS2 12/12.
- Not done here: dialogs (113 DS1 lines; DLG triggers take no rectangle objects) and gname[4] (11 BCS + 4 DLG lines): [gap-cond-event-cell-dialogs](/tasks/gap-cond-event-cell-dialogs.md). Concept: translator internals "Event cell".
