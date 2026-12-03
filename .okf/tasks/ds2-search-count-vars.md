---
type: task
title: 'DS2 build: item totals assigned to variables (SET lnum = SEARCH ...)'
description: 'DS2 scripts store an item''s party total (SEARCH field 1, op 2) in lnum[k] and compare it later (33 assignment TODOs); GPL 24@0x957 searches gname[8] for worn boots.'
status: draft
task_state: open
priority: 7
size: M
depends_on: [ds2-search-leftovers.md]
touches: [tools/translate/core.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: SEARCH totals in variables

**Opened (agent, 2026-12-03):** follow-up of [ds2-search-leftovers](/tasks/ds2-search-leftovers.md); SEARCH notes in
[DS2 field map](/reference/ds2-field-map.md).

## Goal
The DS2 SEARCH TODOs left after ds2-search-leftovers translate or carry an exact reason.

## Do
- `lnum[k] = SEARCH(32766, 16-18, [0 == id, 1 total])` (33 `assignment not expressible` lines, e.g. GPL 80, object
  ids 2960, 3016-3019, 3335) and `WORD +=(lnum[5], SEARCH(...))`: see how each lnum is read afterwards. If it is only
  compared with constants in the same chunk, substitute the SEARCH into the comparison (`core.search_count_formula`
  gives `NumItemsParty[GT|LT]`), or set a local per threshold.
- `lnum[0] = SEARCH(..., [0 == id, 0 op 3])` (4 sites, op 3 on the id field: a count of matches?) and
  `SEARCH(gname[12], 16-18, [0 op 3]) < 4` (GPL 304?): read the op 3 aggregate in dsun-exe-reference.
- GPL 24@0x957 `SEARCH(gname[8], 16-17, boots 1603)` (12 lines, gflag[71] = boots worn): find who calls GPL 24's
  entry at 0x949 and what gname[8] holds there.
- `SEARCH(..., NUMTONAME(lnum[n]))` (7 lines): computed item ids; check whether lnum is a constant in context.

## Done when
DS2 Stage A SEARCH TODO lines (57 after ds2-search-leftovers) drop, checked on one DS2 dialog per form mapped.
