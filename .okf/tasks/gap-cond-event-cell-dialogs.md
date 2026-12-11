---
type: task
title: 'Translation gap: event cell (gname[1]/[2]) in dialogs, and the region register gname[4] in shared scripts'
description: 'Handler scripts now read the event cell as Player1''s cell (gap-cond-event-cell-region); dialogs cannot (no rectangle objects in DLG triggers), so their 113 DS1 cell tests stay TODO, and so do the gname[4] region tests in scripts run from several regions.'
status: draft
task_state: done
parent: gap-cond-event-cell-region
priority: 4
size: M
depends_on: []
touches: [tools/translate/dlgbuild.py, tools/translate/core.py, tools/translate/driver.py]
tags: [translation, ds1, ds2, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-07T00:00:00Z
---

# Translation gap: event cell in dialogs, region register in shared scripts

## Context
- [gap-cond-event-cell-region](/tasks/gap-cond-event-cell-region.md): before a handler runs, DSUN.EXE puts the acting member's cell in gname[1]/[2] (yuan-ti `dsun-exe-reference.md`, "Object": `1A0A:0256`). `bafbuild.build_units` now seeds `getxy` = Player1 for handlers, so `core._pos_cmp` gives `Exists(Player1[l.t.r.b])` in BCS.
- Dialogs: on main after that task, 113 DS1 dialog TODO lines still compare gname[1]/[2] (e.g. G0690001 `GPL 72@0x015c gname[1] < 65`, G1790001 `GPL 173@0x0086 gname[2] < 65`, G2040001 `GPL 197@0x04df gname[2] > 80`). DLG triggers are parsed as text and take no `[l.t.r.b]` object, and dialogs have no `_geom`.
- gname[4] (the party's region): 11 BCS + 4 DLG DS1 lines (G0780105 `GPL 78 gname[4] == 10`, DS238.baf `== 34`, G0070001 / DS12.baf `GPL 7@0x006c == 14`). The driver already makes per-region dialog copies when a dialog reads it (`reads_reg_from(REG_REGION)`).

## Approach
- Dialogs: the starting script knows the area. Either the starting handler (BCS) evaluates each cell test the dialog needs and sets a global per box before `StartDialog` (the dialog tests the global), or the dialog's cell tests use a point trigger GemRB parses in DLG text (check `NearLocation`/`PersonalSpaceDistance`: a circle, not a box; only if exact enough).
- gname[4] in BCS: `AreaCheck("<area>")` of the region (GemRB evaluates it at run time); in dialogs the per-region copy already folds it where the starting region is known.

## Done when
The dialog cell and region TODOs shrink (before/after `todo_summary.py ds1` and `ds2`), a scenario covers a dialog cell test, and the suites pass.

verify: [dialog_event_cell, dialog_event_cell_row]

## Result
Result (2026-12-11): dialog cell tests of the party (Player1 / LastTalkedToBy) read `DSC<X|Y>_<LT|GT|EQ>_<n>` globals that each area script keeps = `Exists(Player1[rect])` (`core._pos_cmp` with `C.DIALOG_CELLS`, `driver.note_cells`, `bafbuild.cell_blocks`); non-static `gname[4]` tests in scripts are `AreaCheckObject("<area>",Player1)` (not in dialogs: DS2 G2120001 forked whole). Big dialogs where the cell globals made `merge_alts` run for over 20 minutes (DS2 G2090001, G2070469) hit a CNF work budget (`CellsTooBig`) and are rebuilt as before (cell tests TODO). `todo_summary.py --main` vs branch: DS1 sites 1417 → 1395, `comparison (gname[1|2]` TODO lines 119 → 64, `gname[4] ==/!=` 12 → 4; DS2 sites 4231 → 4172, cell lines 259 → 202, region lines 28 → 23. Gate passed for DS1 and DS2 (`session.py gate --build`). Scenarios `dialog_event_cell` / `dialog_event_cell_row` (D1RG28 worshipper, S1271761: "north." from row 74, "south." from row 67) proven FAIL on main / PASS here. Rest: [gap-cond-dialog-cell-rest](/tasks/gap-cond-dialog-cell-rest.md) (proposed). Doc: translator-internals.md "Event cell in dialogs".
