---
type: task
title: 'DSO: find doors and containers drawn in new DSO art'
description: 'The DSO notable-scenery table finds doors only by DS1/DS2 door sprites (28 placements); detect DSO doors drawn in its own art from their OJFF/BMP structure so the ships, Altaruk and Rich Tyr rows are not zero.'
status: draft
task_state: done
verify_none: reference page and a gitignored extract script only; no game, tool or test change
parent: dso-scenery-object-names
priority: 9
size: S
depends_on: []
touches: [extract/dso, .okf/reference/dark-sun-online.md]
tags: [dso, research, reference]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# DSO: find doors and containers drawn in new DSO art

**Found** (dso-scenery-object-names, 2026-12-11): 6219 DSO placements use new art that matches no DS1/DS2 sprite,
so the "Notable scenery" table in `.okf/reference/dark-sun-online.md` counts no doors in regions built from new art
(Altaruk, Arena, the ships, Rich Tyr). DSO door ids (e.g. 11330, 14501, matched by sprite to DS2 doors) lie outside
`doors.py`'s DS1/DS2 door ranges, so the id test does not hold for DSO.

**Why:** the region table is a design reference; knowing where the doors are makes it more useful. Low priority,
since DSO is reference only.

## Do
1. Check whether DSO's door objects share a structure with DS2 doors (2-3 frame BMP, closed first and open last;
   OJFF flags; a DSO item record with the door state at +0x10) and test that on the 28 placements already known as doors.
2. If a rule holds, add it to `extract/dso/catalogue/scenery.py` and update the doors column.

## Done when
The doors column uses the structural rule, or the page says why DSO's new-art doors can't be told apart.

## Result (2026-12-12)
No structural rule: the page now says why (dark-sun-online.md, "Why new-art doors can't be told apart"). DS2's door
structure (IT1R row 38, state at +0x10, 2-3 frames) holds only for the 49 door records DSO took from DS2, all already
named `Door`; DSO's own doors and gates are IT1R row 47 with state 0 and often one frame, and unnamed new-art
placements have no RDFF. Best frame rule ("2-3 frames, first frame >= 40 px high") hits 31/52 known door/gate
placements and 80 other named props. Also found: 11330 and 14501 are DS2 2770 `Hole` (BMP 3647, in DS2's door id
range), not doors. `extract/dso/catalogue/scenery.py` (gitignored, in the main checkout) now drops non-`Door` objects
from the door sprites and also counts IT1R row 38: Pirate Cove doors 3 -> 0, UnderTyr 4 -> 2, the rest unchanged.
Follow-up: dso-new-art-door-renders (proposed).
