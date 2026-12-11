---
type: task
title: 'DSO: name its per-region scenery objects by matching sprites to DS1/DS2'
description: 'Most objects placed in DSO regions have no RDFF name (each region has its own id range); match their OJFF sprites to DS1/DS2 objects to name them, so the region catalogue can list notable scenery.'
status: draft
task_state: proposed
parent: dso-region-catalogue
priority: 8
size: S
depends_on: []
touches: [extract/dso, .okf/reference/dark-sun-online.md]
tags: [dso, research, reference]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DSO: name its per-region scenery objects

**Found** (dso-region-catalogue, 2026-12-10): the "Regions" table of `.okf/reference/dark-sun-online.md` lists named
objects only from monster and item RDFFs. Most DSO placements use per-region object ids with no name record
(Altaruk 15600-15760, Pyramid 10878-11000, ...), and the DS2-shared regions renumber DS2's objects (Pyramid +1211,
Yuan-ti Tunnels +1217), so "notable objects" is thin for the new regions.

**Why:** the catalogue is a design reference; knowing which regions hold shops, altars, doors, traps or wells is
the useful part, and DSO is reference only (nothing shipped), so this is low priority.

## Do
1. For each placed DSO object, take its OJFF sprite (`bmp_id`) and match the decoded frame against DS1/DS2 OJFF
   sprites (and the DS2 names reachable from their RDFFs / scripts); also use `doors.py`'s door ranges if they hold.
2. Add a "notable scenery" column (counts of doors, containers, named props) to the table; data stays in
   `extract/dso/`.

## Done when
Each real region in the table lists its notable scenery, or the page says why a region's objects stay unnamed.
