---
type: task
title: 'DS1 gap: BITSNOOP on object flag words (15 sites left)'
description: 'BITSNOOP on obj_special(0x27|0x28).0 (door closed bit of a computed object) and obj_special(0x26).71.35-37 / .17 with mask 512, still assumed true.'
status: draft
task_state: proposed
parent: gap-cond-bitsnoop
priority: 5
size: S
depends_on: []
touches: [tools/translate/core.py]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS1 gap: BITSNOOP on object flag words

**Opened (agent, 2026-12-10)** from [gap-cond-bitsnoop](/tasks/gap-cond-bitsnoop.md), which mapped the variable forms (53 -> 15 sites).

**Justification:** these 15 conditions are still assumed true: GPL 74's lever checks (`obj_special(0x28).0, 1` after `RANGE(gname[5], NUMTONAME(gnum[59]))`) open or close a door whatever its state, and GPL 114/138's `obj_special(0x27).0, 1` talk-handler tests always take the "closed" branch.

## Approach
1. GPL 74@0x0621/0x0659: `gnum[59]` holds an object id; check whether it only takes a few constant values (doors) and fork on them (`Global("GN059",..)` + `OpenState`).
2. GPL 114@0x0769/0x0837, 138@0x046d: find what gname[7] is in those handlers (owner a door or a container?) and map to `OpenState` / container state if it is.
3. `obj_special(0x26).71.35-37` and `.17` with 512 (GPL 210, 119): read the field in yuan-ti `dsun-exe-reference.md`; map or record as not expressible.

## Done when
The BITSNOOP group in `tools/todo_summary.py ds1` shrinks or each remaining site has a recorded reason.
