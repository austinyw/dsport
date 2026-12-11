---
type: task
title: 'Translation gap: the remaining dialog cell tests (GETXY of other objects, computed bounds)'
description: 'After gap-cond-event-cell-dialogs, 64 DS1 TODO lines still compare gname[1]/[2]: cells read by GETXY of a non-party object (gname[8]/[12]) and bounds computed from lnum (gname[1] < lnum[0] - 1).'
status: draft
task_state: proposed
parent: gap-cond-event-cell-dialogs
priority: 5
size: M
depends_on: []
touches: [tools/translate/core.py, tools/translate/bafbuild.py, tools/translate/driver.py]
tags: [translation, ds1, ds2, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# Translation gap: the remaining dialog cell tests

## Context
- [gap-cond-event-cell-dialogs](/tasks/gap-cond-event-cell-dialogs.md) turned dialog cell tests of the party (Player1 / LastTalkedToBy) into `DSC<X|Y>_<LT|GT|EQ>_<n>` globals that each area script keeps (`bafbuild.cell_blocks`). DS1 `comparison (gname[1|2] ...)` TODO lines went 119 -> 64.
- Left (DS1, grouped by text): 23 `gname[1] < (lnum[0] - 1)` (+3 with lnum[2]): the bound is a value computed earlier; 12 `gname[1] == 117` (G1160025 Churrr, GPL 116@0x1ae5), 7 `> 53`, 3 `gname[2] > 80` (G2040001, GPL 197@0x04df), 2 `gname[1] < 65` (G0690001/G0720001, GPL 72@0x015c), and singles. The constant ones are cells read by a GETXY of an object that is not a party stand-in (e.g. gname[8]/[12]), or set where the builder loses track of `getxy`.

- Also left: `gname[4] ==/!=` in dialogs (DS1 4, DS2 23 lines; a talk dialog's speaker can follow the party, so the region is not static; as `AreaCheckObject` literals G2120001 forked whole), and the big DS2 dialogs that fall back to TODO cell tests under the CNF budget (`dlgbuild.CellsTooBig`: G2090001, G2070469). A cheaper CNF for conditions that differ only in one cell literal would let them keep the globals.

## Approach
- For each constant group, find the GETXY that set the register (`tools/gpl.py` disassembly of the chunk at the address) and, when it is a placed creature, keep a global per test in the area script as for the party (`Exists("<DSn>"[rect])`, script name from the area yaml).
- Computed bounds (`lnum[0] - 1`): see whether lnum[0] is a cell of another GETXY (a relative test, `RANGE`-like) and map it to a distance trigger, or leave it noted.

## Justification
Each assumed-true cell test plays a branch the original only plays in one part of the map (e.g. which way the guard points), so the port shows the wrong line elsewhere.

## Done when
The DS1/DS2 `comparison (gname[1|2]` TODO counts shrink (before/after `todo_summary.py`), a scenario covers one of the new cases, and the suites pass.
