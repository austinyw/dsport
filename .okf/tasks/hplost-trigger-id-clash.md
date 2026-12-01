---
type: task
title: 'HPLost trigger id shadowed by NextTriggerObject'
description: 'Our trigger.ids gives HPLost 0x40E0, which GemRB''s unhardcoded/shared/gemtrig.ids uses for NextTriggerObject: GemRB logs "nexttriggerobject overrides existing trigger 16608 hplost", so a compiled HPLost runs as NextTriggerObject.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [tools/gen_ids.py, gemrb/override/trigger.ids, tools/harness.py]
tags: [scripts, ids]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T04:00:00Z
---

# HPLost trigger id shadowed by NextTriggerObject

## Goal
Every trigger in our trigger.ids keeps the meaning we compile it with.

**Result (2026-12-01):** HPLost/GT/LT renumbered to gemtrig.ids' 0x4117-0x4119; no other EXTRA trigger/action code clashes with gemtrig.ids/gemact.ids; no BCS used HPLost. The NextTriggerObject line is gone; what remains is GemRB's same-name false alarm (filed [upstream-trigger-override-false-alarm](/tasks/upstream-trigger-override-false-alarm.md)). The harness now fails any run whose log shows a real (different-name) id override.

## Context
- Found by [init-shared-tail](/tasks/init-shared-tail.md) (2026-12-01): every GemRB run logs `[GameScript]: nexttriggerobject(o:object*) overrides existing trigger 16608 hplost(o:object*,i:hit points*)`. GemRB merges `D:\Downloads\gemrb\gemrb\gemrb\unhardcoded\shared\gemtrig.ids` (0x40e0 NextTriggerObject, 0x40ff UsedExit, 0x4100, 0x4116-0x4119 OriginalClass/HPLost/HPLostGT/HPLostLT) over ours.
- `gen_ids.EXTRA_TRIGGERS` numbers HPLost/HPLostGT/HPLostLT 0x40E0-0x40E2; gemtrig.ids already has them at 0x4117-0x4119.
- Check which BCS use HPLost (grep `16608`/`16609`/`16610` in build/ds1/override) and whether any scenario covers them.

## Approach
Renumber HPLost* to gemtrig.ids' codes (or drop them from EXTRA_TRIGGERS if the merge already supplies them), regenerate trigger.ids, check the log line is gone; also check every other EXTRA id against gemtrig.ids / gemact.ids.

## Done when
No "overrides existing trigger" line in a run log; all scenarios pass.
