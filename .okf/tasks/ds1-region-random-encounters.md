---
type: task
title: 'DS1: check the region-entry random encounters (GPL 98) now that they run'
description: 'GPL 98 (called by region MAS inits, `RAND(99) < gnum[77]`) was skipped until gap-cond-get-status; check what its translated blocks spawn and that they behave, and why each region BAF grew ~200-290 KB.'
status: draft
task_state: done
parent: gap-cond-get-status
priority: 4
size: M
depends_on: []
touches: [tools/translate/bafbuild.py, tools/translate/core.py, tools/translate/dlgbuild.py, tests/scenarios]
tags: [translation, ds1, gameplay]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# DS1: check the region-entry random encounters

**Opened (agent, 2026-12-12):** from [gap-cond-get-status](/tasks/gap-cond-get-status.md).

## Context
- GPL 98@0x0001 `ACCUM <= RAND(99) < gnum[77]`; the MAS inits set gnum[77] (0, 10, 25, ... 100) and CALL_GLOBAL 98. Until gap-cond-get-status the comparison was untranslatable and the whole encounter body skipped ("body skipped"), so no region-entry encounter ever happened.
- Now it is `OR` over gnum[77]'s values of `Global("GN077",v) & RandomNumLT(100,v+1)`, and the body is translated: DS1 BAF total 6.7 -> 10.2 MB, e.g. D1RG23.baf 6 KB -> 249 KB (379 blocks, mostly GPL98 sites forked per region check). New gaps inside it showed up (`SET(lnum[7], lnum[13])` and similar, "assignment not expressible").

## Approach
1. Enter a region with gnum[77] = 100 in a scenario and see what spawns (monsters, positions, hostility).
2. Look at why the body forks so much (AreaCheckObject chains per region) and whether a smaller form fits.

## Findings (2026-12-18)
- **Nothing spawned.** Live D1RG05 (MAS 5: gnum[77] = 100) on main: GPL 98's blocks ran (gflag[189] = 1, tail
  resets) but made none of region 5's table monsters (171, 70, 176, 151, 265, 158, 293, 150, 291); every GPL 98
  CLONE site was `IF(CLONE(NUMTONAME(lnum[1]), ...) > 0)` "body skipped", 0 CreateCreature from GPL 98 in any BAF.
  The monster is a runtime value: `lnum[1] = lnum[11] = gnum[62..27]` is copied after a loop cut (12,102
  "assignment not expressible" TODOs), counts and cells are RANDs, and each RAND forks (D1RG23: 379 blocks).
- **Cost:** ~25 resume units per calling region, one per script pass, in front of the rest of the MAS init: in
  D1RG05 the renegade (DS289, GPL 99@0x0393 right after the call) appeared 60-80 s after entry. 24 of the 25
  "condition too big for CNF; block left out" drops came from it.
- **Done here:** `core.CALL_ENTRY` walks only GPL 98's tail (0x0280). Region BAFs 6.01 -> 3.15 MB, GPL 98 TODOs
  12,102 -> 0, CNF drops 25 -> 1, D1RG05 resume points 28 -> 3. The real encounter (a runtime state machine;
  GPL 98's logic written out) is [ds1-encounter-runtime-form](/tasks/ds1-encounter-runtime-form.md).

verify: [region_encounter_init_fast]

**Result:** GPL 98's encounter body, which spawned nothing, is no longer translated; what players notice: D1RG05's
renegade (DS289) appears within seconds of entering instead of after 60-80 s, and no phantom "encounter about" flag
(scenario `region_encounter_init_fast`, proven against main). Encounters themselves: follow-up task.

## Justification
The encounters are original gameplay that now runs for the first time; nobody has checked that they spawn sensibly, and the BAF growth may cost script time per tick.
