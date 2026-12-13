---
type: task
title: 'DS1: check the region-entry random encounters (GPL 98) now that they run'
description: 'GPL 98 (called by region MAS inits, `RAND(99) < gnum[77]`) was skipped until gap-cond-get-status; check what its translated blocks spawn and that they behave, and why each region BAF grew ~200-290 KB.'
status: draft
task_state: open
parent: gap-cond-get-status
priority: 4
size: M
depends_on: []
touches: [tools/translate/bafbuild.py, tools/translate/core.py, tests/scenarios]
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

## Justification
The encounters are original gameplay that now runs for the first time; nobody has checked that they spawn sensibly, and the BAF growth may cost script time per tick.
