---
type: task
title: 'DS2: the warded door to region 67 (object field 7 bits)'
description: 'Region 67 (D2RG43) and through it 68 (D2RG44) are unreachable: the only way in, GPL 137@0x050e "Do you go down the stairs?", runs once all four wards of a D2RG32 door are off, a bit set kept in the door''s own object field 7 (obj_special(0x2c).7 after SET_OTHER(gname[8])), which the translator cannot read or write.'
status: draft
task_state: in-progress
priority: 3
size: M
depends_on: [/tasks/ds2-region-reachability.md]
touches: [tools/translate/core.py, tools/translate/actions.py, tools/translate/bafbuild.py, tests/scenarios]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2: the warded door to region 67 (object field 7 bits)

**Opened (agent, 2026-12-03):** from [ds2-region-reachability](/tasks/ds2-region-reachability.md). After it, `tools/area_reach.py` (DS2 Stage A output) reaches 17 of 19 areas from D2RG32; D2RG43 (region 67) and D2RG44 (68) stay out.

- The only party TELEPORT into 67 is GPL 137@0x058e (`lnum[5] = 67`, then the travel routine @0x0dc6), inside @0x050e ("The stench of death and decay assaults you as you peer down the steps ... Do you go down the stairs?").
- @0x050e is called from @0x01e8 (a USEWITH of an elemental item on the door: `SET_OTHER(gname[8])`, `(obj_special(0x2c).7 & lnum[0]) > 0`, else `obj_special(0x2c).7 |= lnum[0]` "the rune controlling the <element> ward disappears") and @0x02e1 (USE: `SET_OTHER(gname[7])`, `(obj_special(0x2c).7 & 15) == 15`).
- Translated today (D2RG32.baf): `SET_OTHER of a computed object` and `comparison ((('special', 44).7 & lnum[0]) > 0); body skipped`.
- 68 then needs region 67's portal, GPL 20@0x0561 (`D2RG4305`): its facing test now translates (bafbuild.walk_in_facing) and `(gnum[27] & 15) == 15` now translates to four BitChecks; check gnum[27]'s bits are set by the four element calls (@0x07e7, `lnum[1]` = 1/2/4/8). Its dialog S020FFAE has the TODO `GPL 20@0x0857 SET(gnum[27], (gnum[27] &~ lnum[1])) -- assignment not expressible` (a dialog-side bit clear: core.bit_set_actions is not reached there).

## Do
- Give an object's field 7 a global per object (it is the object's own scratch word here), readable and writable through SET_OTHER(gname[7]) (the used object, static in its handler) and gname[8] in a USEWITH handler.
- Scenario: the four wards off, then USE the door and go down to D2RG43; then the portal to D2RG44.

## Done when
`tools/area_reach.py` reaches D2RG43 and D2RG44, and the scenario passes.
