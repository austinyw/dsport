---
type: task
title: 'DS2 sub-map regions: MAP_BORDER and OVERHEAD_MAP (REQUEST 33/34)'
description: 'DS2 scripts limit the view to a part of a region (REQUEST 33) and switch its automap picture (34); find which regions hold several sub-maps and give them their own bounds in GemRB.'
status: draft
task_state: open
priority: 5
size: M
depends_on: []
touches: [tools/translate/actions.py, tools/build_ds2.py]
tags: [ds2, translator, areas]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 sub-map regions

**Opened (agent, 2026-12-03):** from [ds2-request-codes](/tasks/ds2-request-codes.md). REQUEST 33 (`MAP_BORDER`, 92 sites, e.g. D2RG01 GPL 48@0x00b7 `REQUEST(33, gname[7], 26016, 103082)`) clamps the camera to a cell rectangle of the region; REQUEST 34 (`OVERHEAD_MAP`, 39 sites) picks the automap BMP `region*25 + a + 20100` ([DS2 REQUEST codes](/reference/ds2-request-codes.md)). So one DS2 region can hold several maps (floors, buildings) shown one at a time.

## Do
- List the regions and rectangles the scripts set (most are constant; some computed from locals, `lbignum[0] = lnum[6] * 1000 + lnum[7]`), and the BMPs 20100+ that exist.
- Decide per region: split the area into one GemRB area per sub-map (then 33 becomes part of the teleport), or keep one area and accept that the view can scroll past the border (GemRB has no scroll clamp action). If a choice changes how the game looks, ask the user (needs-user).
- Translate 33/34 accordingly; a scenario for one sub-map region.

## Done when
No `MAP_BORDER`/`OVERHEAD_MAP` TODO left in the DS2 build, or each that stays has a recorded reason.
