---
type: task
title: 'DS2: TELEPORT into a sub-map travels to its sub-area'
description: 'Translate TELEPORT to a cell of a split region as travel to the sub-area that holds it; REQUEST 33/34 then need nothing and 38 is rebased; scenario for one room change.'
status: draft
task_state: proposed
priority: 5
size: M
parent: ds2-sub-map-regions
depends_on: [/tasks/ds2-submap-area-split.md]
touches: [tools/translate/actions.py, tools/translate/core.py]
tags: [ds2, translator, areas]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS2: TELEPORT into a sub-map travels to its sub-area

**Opened (agent, 2026-12-10):** step 4 of the [ds2-sub-map-regions](/tasks/ds2-sub-map-regions.md) plan.

## Do
- `TELEPORT(32766, region, x, y)` (the party) and object teleports: pick the target sub-area by containment in [ds2-submap-table](/tasks/ds2-submap-table.md) and rebase the coordinates to its origin. Same-region TELEPORTs between rooms become `LeaveAreaLUA`. `actions.ends_handler` notes that same-region moves don't end a DS2 handler, but cross-area travel in GemRB does: check what runs after it.
- Computed targets (`TELEPORT(32766, lnum[11], lnum[0], lnum[1])` in GPL 4): resolve them through the same COMPARE cases, else leave a TODO with the reason.
- REQUEST 33 and 34: no actions (the area is the border, its map is the picture). REQUEST 38: `MoveViewPoint` in sub-area coordinates.
- A scenario: walk through one room change in a small split region (D2RG44 or D2RG3D, two halves each) and check the area, position and view.

## Done when
No `MAP_BORDER`/`OVERHEAD_MAP` TODO is left in the DS2 build (4418 lines on 2026-12-10), or each one that stays has a recorded reason, and the scenario passes.

## Justification
This is the parent task's "Done when"; without it scripts can't reach the split areas.
