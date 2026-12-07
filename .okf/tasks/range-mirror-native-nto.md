---
type: task
title: 'Translate party-to-creature RANGE with NextTriggerObject instead of mirror globals'
description: 'GemRB #2616 (merged 2026-12-06, on ship-install since ship-merged-upstream-fixes-1206) makes NextTriggerObject(X) evaluate the next trigger with X as the Sender, so the 41 RANGE mirror globals can become NextTriggerObject("DS<oid>") Range(Player1,<3n>) and the mirror blocks can go.'
status: draft
task_state: open
priority: 4
size: M
depends_on: [/tasks/ship-merged-upstream-fixes-1206.md]
touches: [tools/translate/core.py, tools/translate/driver.py, tools/translate/bafbuild.py, tools/gen_ids.py, tests/scenarios/range_mirror.json]
tags: [translator, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-07T00:00:00Z
---

# RANGE between the party and a creature: native NextTriggerObject

## Context
- [range-party-distance](/tasks/range-party-distance.md) chose route A (a mirror global counted in X's own CRE script) because stock 0.9.5's `NextTriggerObject` did not change the Sender; route B was kept "as the later swap if the engine fix reaches a GemRB release". The 2026-12-05 decision ([Port decisions](/decisions/port-decisions.md), "GemRB version") replaces that wait: port workarounds for merged upstream fixes are dropped as soon as `ship-install` carries the fix, and the port states the minimum GemRB release.
- [upstream-next-trigger-object](/tasks/upstream-next-trigger-object.md) is GemRB #2616, merged 2026-12-06 and on `ship` since [ship-merged-upstream-fixes-1206](/tasks/ship-merged-upstream-fixes-1206.md) (both IDs 0x40E0 and 0x4100 are recognised).
- Route B as sketched in [range-party-distance-port](/tasks/range-party-distance-port.md): add `0x40E0 NextTriggerObject(O:Object*)` to `gen_ids.EXTRA_TRIGGERS` if the compiler needs it, emit two lines (`NextTriggerObject("DS<oid>")` then `Range(Player1,<3n>)`; a negation goes on the second line, and `NextTriggerObject` does not count in `OR(n)`). Check how the party side (Player1 / LastTrigger / LastTalkedToBy) maps once X is the Sender: `LastTrigger` would then be X's, not the owner's.
- What goes: `core.mirror_formula` -> `driver.Ctx.range_mirror` -> `bafbuild.mirror_blocks` and the `DSRG<oid>_<n>` globals, plus [range-mirror-stale-count](/tasks/range-mirror-stale-count.md) (the stale count of copies) if the native form removes it.

## Done when
The 41 mirrored sites compile to `NextTriggerObject` + `Range`, no `DSRG*` global is written, `range_mirror` (renamed if apt) passes on `ship-install` and fails on stock 0.9.5 behaviour (prove), `todo_summary.py` totals before/after are in the result, and the port's minimum GemRB note names the first release with #2616.
