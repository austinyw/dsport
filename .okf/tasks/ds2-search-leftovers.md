---
type: task
title: 'DS2 build: SEARCH range 16-17 and value SEARCHes'
description: 'core.search_formula now takes DS2''s whole-inventory SEARCH (field 0, range 16-18); range 16-17 (14 lines), SEARCH used as a number (33 assignments, quantity totals) and computed targets stay untranslatable.'
status: draft
task_state: open
priority: 6
size: S
depends_on: [ds2-field-codes.md]
touches: [tools/translate/core.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: SEARCH leftovers

**Opened (agent, 2026-12-03):** follow-up of [ds2-field-codes](/tasks/ds2-field-codes.md); SEARCH notes in
[DS2 field map](/reference/ds2-field-map.md).

## Goal
The remaining DS2 SEARCH TODOs (63 lines in the DS2 Stage A) translate or carry an exact reason.

## Do
- Range 16-17 (`SEARCH over words ('ds2', 16, 17)`, 14 lines; GPL `gname[5]`/`gname[8]` for object 1603): check in
  DS2's DSUN.EXE SEARCH word walk whether the end offset is inclusive (ready + weapon lists = equipped) or not
  (ready list only), then map it (GemRB `HasItemEquiped` / `HasItem`).
- Two-criterion SEARCHes `[(0, 4, id), (1, 2, None)]` total an item's quantity (field 1): used in comparisons or
  assignments (`NumItemsParty`-style triggers?).
- `SEARCH for a computed object` (6) and `no mapping for SEARCH` (3): look at the sites.

## Done when
DS2 Stage A SEARCH TODO lines drop, checked on one DS2 dialog per form mapped.
