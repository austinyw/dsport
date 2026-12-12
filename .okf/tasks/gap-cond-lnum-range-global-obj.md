---
type: task
title: 'DS1 translation gap: a local set from RANGE to an object held in a global (16 sites)'
description: 'lnum[0] = RANGE(gname[5], NUMTONAME(gnum[n])) and a later test (GPL 3@0x006d, GPL 74@0x0612) stays untranslatable: the object is a runtime global, unknown to the static walk.'
status: draft
task_state: proposed
parent: gap-cond-engine-lnum
priority: 6
size: M
depends_on: []
touches: [tools/translate/core.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# DS1 gap: RANGE to an object held in a global, kept in a local

**Opened (agent, 2026-12-12):** from [gap-cond-engine-lnum](/tasks/gap-cond-engine-lnum.md). `core.call_var_formula` now tests a local set from RANGE as the RANGE itself, but only when both objects are fixed (names, gname[5|6|7]). Left: 16 sites whose second object is `NUMTONAME(gnum[n])` (GPL 3@0x006d..0x0145, gnum[5..11]; GPL 74@0x0188, 0x0612, 0x0647, gnum[4]/[59]), plus GPL 119@0x101a / GPL 124@0x1002 (`NUMTONAME(lnum[k])`) and GPL 203@0x01c6 (`RANGE(gname[8], name(-147))`).

## Justification
GPL 74 is the healers' and party-walk code (gnum[59] the door/target object), GPL 3 a global routine called from many regions; their guards are assumed true today.

## Approach
1. Find what writes gnum[4..11]/[59] (`scan_var_values`: if every write is NAMETONUM(name(-x)) of a small set, split the test per object like the money VAR_VALUES cases).
2. Make `call_var_set` accept such an argument, with the per-value cases.
3. A scenario for one GPL 74 site.
