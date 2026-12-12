---
type: task
title: 'DS1 translation gap: register-identity leftovers (17 sites)'
description: 'What is left of `condition: field of (...)` after gap-cond-register-is-object: GPL 137 gname[12]/gname[8] identity, GPL 114 script-dialog gname[6]/[7], and single sites.'
status: draft
task_state: proposed
parent: gap-cond-register-is-object
priority: 4
size: S
depends_on: []
touches: [tools/translate/core.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# DS1 gap: register-identity leftovers

**Proposed (agent, 2026-12-11)** by [gap-cond-register-is-object](/tasks/gap-cond-register-is-object.md), which took the group from 32 to 17 sites by giving object-trigger handlers gname[8] = their object.

## Why
17 `condition: field of (...)` sites still assume true or skip a body (`tools/todo_summary.py ds1`), so the scripts behind them run the wrong branch.

## Context (DS1 todo at the parent's branch)
- GPL 137@0x11c6 / 0x1170 / 0x119e: `(special 44).72 != name(-29)` (gname[12], 9 lines), where SET_OTHER took a computed object.
- GPL137@0x10bc: `(special 40).72 == name(-37)` in DS90.baf (4 copies, body skipped): gname[8] after an engine call.
- GPL 114@0x004a/0x0067/0x0099/0x00a8 in script dialogs S124E127, S122FDE9, S122616E: gname[6]/[7] of a dialog started from a handler (the dialog does not get the handler's object).
- One each: GPL 122@0x0260, 46@0x0903, 57@0x0876/0x0b0b, 47@0x0d7a, 26@0x0108, 86@0x0291, 164@0x03a4, 141@0x04de.

## Approach
1. GPL 114: pass the starting handler's object (gname[6]/[7]/[8]) into the script dialog seed, like `_reg8` already is (`driver` dialog seed).
2. GPL 137: read what sets gname[12]/[8] before each site; resolve where it is a fixed object.
3. Record the rest.

## Done when
The group shrinks (before/after from `tools/todo_summary.py ds1`), a scenario covers the most common form, and the suite passes.
