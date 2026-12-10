---
type: task
title: 'DS2 sub-areas: scripts and objects across rooms'
description: 'After the split, fix what a DS2 region script did across its rooms: MAS init blocks per area, triggers and actions on creatures now in another sub-area, region-wide state.'
status: draft
task_state: proposed
priority: 5
size: M
parent: ds2-sub-map-regions
depends_on: [/tasks/ds2-submap-teleports.md]
touches: [tools/translate/bafbuild.py, tools/translate/core.py]
tags: [ds2, translator, areas]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS2 sub-areas: scripts and objects across rooms

**Opened (agent, 2026-12-10):** step 5 of the [ds2-sub-map-regions](/tasks/ds2-sub-map-regions.md) plan.

## Do
- The MAS region init (`bafbuild`: the `DS_AREA` guard and `AreaCheckObject`) runs once per region entry in DS2. Decide per split region whether it goes in the first sub-area's script or a shared one, and make sure it does not run again on each room change.
- List the GPL actions and triggers that name an object placed in a different sub-map from the handler's (CLONE, SET_FIELD, DAMAGE, SEARCH, conditions on its state). GemRB acts only on actors in the current area: move the state to globals, or use `ActionOverride` across areas where GemRB allows it, and leave a TODO with a reason otherwise.
- Count the cross-room references per region before and after.

## Done when
Every cross-room reference is translated or listed with a reason, and the DS2 suite and the room-change scenario pass.

## Justification
The parent's option 2 notes that intra-region triggers and object references become cross-area logic. This is kept apart from the teleports so each change stays reviewable.
