---
type: task
title: 'DS1 translation gap: which object a register holds (field of special N, 39 sites)'
description: '`(special N).72 == name(-M)` switches: GPL124 sets SET_OTHER(gname[8]) and switches on gname[12] (20 sites); gname[8] 9, gname[7] 7.'
status: draft
task_state: open
priority: 4
size: S
depends_on: []
touches: [tools/translate/core.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: register-identity switches

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- Group `condition: field of (...)` 39 sites: special 44 (gname[12], the SET_OTHER register) 20, all in GPL124 (rgn28 info point 1311, `GPL124@0x0e47 IFCOMPARE(name(-1311), 3716)`, after `SET_OTHER((special 40).72)` at 0x0e35); special 40 (gname[8]) 9 (`!=` assumed true, S002DEFB `2@0x24bb`); special 39 (gname[7]) 7; special 38 3.
- gname[7] in USEWITH handlers is already resolved (object-triggers.md, "USEWITH"); SET_OTHER of a constant sets `env["_reg12"]` (translator-internals.md).

## Approach
1. SET_OTHER(gname[8]) followed by a switch on gname[12]: treat gname[12] as an alias of gname[8].
2. gname[8] == object in a handler registered on several objects: split per registration (the object is known per handler copy).
3. Record leftovers.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.
