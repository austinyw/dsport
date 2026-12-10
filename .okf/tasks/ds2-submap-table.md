---
type: task
title: 'DS2 sub-map table: every region''s rooms, borders and pictures'
description: 'Build-time table of each DS2 region''s sub-maps (cell rect from REQUEST 33, picture from REQUEST 34, the TELEPORT cells that enter it), with the COMPARE-table borders resolved.'
status: draft
task_state: done
priority: 5
size: M
parent: ds2-sub-map-regions
depends_on: []
touches: [tools/translate/submaps.py, .okf/reference/ds2-sub-maps.md]
tags: [ds2, translator, areas]
verify_none: 'build-time table module and reference page only; no build input, game file or scenario changes (nothing imports submaps.py yet); proof is tools/translate/submaps.py --selftest'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS2 sub-map table

**Opened (agent, 2026-12-10):** step 1 of the [ds2-sub-map-regions](/tasks/ds2-sub-map-regions.md) plan (the user chose to split sub-map regions into separate areas, 2026-12-07).

## Do
- Walk every DS2 GPL/MAS chunk (the translator's IR, not the partial `extract/ds2/gpl` dumps: only 258/350 disassemble there) for the sequence TELEPORT(32766, region, x, y) → REQUEST 34 → REQUEST 33 → REQUEST 38, and record per region: sub-map rect (cells), BMP index, entry cells.
- Resolve the 9 "dynamic" borders (GPL 4, 21, 30, 38, 74, 119, 244, 268, 313): GPL 4@0x03cd is a `COMPARE(gnum[12])` table of constant corners (`lnum[6..9]`), so each case gives one rect. List the cases per GPL.
- Check that a region's rects don't overlap and that every TELEPORT target in the region falls in exactly one. List the exceptions (a full-region rect around rooms, cells outside every rect).
- Write the table into a `.okf/reference/ds2-sub-maps.md` page and expose it to the build (`submaps.table(game)`).

## Done when
A selftest prints the table for all 16 regions that call REQUEST 33, with every border resolved or listed with a reason, and the overlap check run.

## Justification
Steps 2-5 all need region → rects. The parent's inventory counts sites but has no rects for the large regions (D2RG38: 24 rooms).

**Result (2026-12-10):** `tools/translate/submaps.py` scans all 92 REQUEST 33 sites in the GPL/MAS IR (the build reaches 59 today) and `table('ds2')` returns 121 sub-maps in 18 regions (exactly the region BAFs with MAP_BORDER TODOs; the 16 in the plan was low). All 9 computed borders resolve (COMPARE cases or constant runs; GPL 4: 9 cases over D2RG41/42); 3 runs in GPL 241/244 that set the corners for another use are ignored. `--selftest` prints the table and checks (passed): overlaps, entries outside every rect, and one ambiguous site (GPL 38, D2RG01 or D2RG36) handed to [ds2-submap-area-split](/tasks/ds2-submap-area-split.md). Page: [DS2 sub-maps](/reference/ds2-sub-maps.md).
