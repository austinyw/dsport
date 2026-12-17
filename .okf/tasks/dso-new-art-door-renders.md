---
type: task
title: 'DSO: spot new-art doors by looking at the 2-3 frame sprites'
description: 'Render frame 0 and the last frame of the 116 unnamed DSO placements whose BMP has 2-3 frames and mark which are doors by eye, so the scenery table can count doors in Altaruk, the ships and Rich Tyr.'
status: draft
task_state: done
verify_none: reference-only doc change (DSO is never ported); no game, tool or test input touched
parent: dso-new-art-doors
priority: 9
size: S
depends_on: []
touches: [extract/dso, .okf/reference/dark-sun-online.md]
tags: [dso, research, reference]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# DSO: spot new-art doors by looking at the 2-3 frame sprites

**Found** (dso-new-art-doors, 2026-12-12): no data rule tells DSO's own doors apart. Unnamed new-art placements have
no RDFF, and a frame rule ("2-3 frames, first frame >= 40 px high") also matches 80 placements of other props. Only
116 unnamed placements have a 2-3 frame BMP, so any new-art door that opens by frame is among them (single-frame
doors, like DSO's 14 `Gate`s, can't be found this way at all).

**Why:** the doors column of the DSO "Notable scenery" table reads zero for regions built from new art. Low value:
DSO is reference only; do it only if the user wants that column complete.

## Do
1. List the distinct BMPs of those 116 placements (`dsimg.decode_object` frame 0 and last) into one contact sheet
   PNG in the scratchpad, and mark door sprites by eye (a door: closed leaf first, swung leaf last).
2. Add the door BMP ids to `extract/dso/catalogue/scenery.py` and update the doors column.

## Done when
The doors column counts the new-art doors found by eye, or the page says none of the 116 are doors.

## Result
Done (2026-12-12): none are doors. By the rule "no RDFF, not a creature, no sprite-match name, 2-3 frame BMP" there
are 93 placements of 42 BMPs; a contact sheet of every frame (build/doorsheet.png, not kept) shows effects, NPC
poses, tentacles, cobwebs, a tent, sails, a desk and two guild-hall cabinets (BMP 3507/3508, open frame shows a dark
inside, standing in the room, not in a wall). The doors column stays; dark-sun-online.md "Notable scenery" says why.
