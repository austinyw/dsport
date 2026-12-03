---
type: task
title: 'DS2 build: SEARCH range 16-17 and value SEARCHes'
description: 'core.search_formula now takes DS2''s whole-inventory SEARCH (field 0, range 16-18); range 16-17 (14 lines), SEARCH used as a number (33 assignments, quantity totals) and computed targets stay untranslatable.'
status: draft
task_state: done
priority: 6
size: S
depends_on: [ds2-field-codes.md]
touches: [tools/translate/core.py, tools/translate/actions.py]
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

**Result (2026-12-03):** 63 -> 57 SEARCH TODO lines. DSUN.EXE's walk (both games, same bytes) ends before the last
field's offset, so range 16-17 is the ready list: the boots (1603) worn -> `HasItemEquiped` (D2RG0104.baf: OR over
Player1-4); total quantity compared with a number -> `NumItemsPartyGT("DI02960",0)` (dialog S144341A); bare SEARCH
statements (GPL 264) -> nothing. The 16-17 lines left are GPL 24's `SEARCH(gname[8])` (computed object); the
assignments of totals, op-3 searches and NUMTONAME targets went to [ds2-search-count-vars](/tasks/ds2-search-count-vars.md).
DS1 Stage A output unchanged (no DS1 site has these forms).

## Do
- Range 16-17 (`SEARCH over words ('ds2', 16, 17)`, 14 lines; GPL `gname[5]`/`gname[8]` for object 1603): check in
  DS2's DSUN.EXE SEARCH word walk whether the end offset is inclusive (ready + weapon lists = equipped) or not
  (ready list only), then map it (GemRB `HasItemEquiped` / `HasItem`).
- Two-criterion SEARCHes `[(0, 4, id), (1, 2, None)]` total an item's quantity (field 1): used in comparisons or
  assignments (`NumItemsParty`-style triggers?).
- `SEARCH for a computed object` (6) and `no mapping for SEARCH` (3): look at the sites.

## Done when
DS2 Stage A SEARCH TODO lines drop, checked on one DS2 dialog per form mapped.
