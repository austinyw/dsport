---
type: task
title: 'DS2: scenario for the fight-over and death handlers'
description: 'Test in GemRB that the DS2 fight-over handler (object 2975, CombatCounter latch DSFIGHT) runs once a fight ends and the death handlers (2976) count each death, on the umber hulk ambush of D2RG45 (GPL 324@0x08cc, GPL 325@0x0cbb).'
status: draft
task_state: open
priority: 4
size: M
depends_on: []
touches: [tests/scenarios]
tags: [ds2, harness, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2: scenario for the fight-over and death handlers

**Opened (agent, 2026-12-03):** from [ds2-unplaced-use-triggers](/tasks/ds2-unplaced-use-triggers.md), which translated them and checked only the BAF/BCS.

## Context
- See "DS2 event pseudo-objects" in [Object triggers](/translation/object-triggers.md).
- D2RG45: GPL 324 clones umber hulks 404 and counts them in gnum[149] (`GN149`), registers fight-over handler 2 and FIGHTs; GPL 325@0x0cbb (death handler 2) decrements GN149 per hulk death; after the fight, handler 2 prints "Please! Before they come back! Help me!" unless gflag[732].
- Unknowns: whether GemRB's game-wide CombatCounter rises for the cloned hulks (the latch needs `CombatCounterGT(0)`), and whether SPRITE_IS_DEADDS404 counts each clone.

## Done when
A `harness.py --ds2` scenario kills the hulks and expects GN149 to reach its end value and the plea string (or the fight-over handler's var) to show up; failures become follow-ups.
