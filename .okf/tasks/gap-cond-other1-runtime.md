---
type: task
title: 'DS1 translation gap: gname[12]/gname[8] left by an earlier script (runtime OTHER registers)'
description: 'Identity tests of gname[12] (SET_OTHER) and gname[8] whose value comes from another handler or a short-circuited engine call: track the register in a runtime global instead of assuming true.'
status: draft
task_state: proposed
parent: gap-cond-register-leftovers
priority: 4
size: M
depends_on: []
touches: [tools/translate/core.py, tools/translate/actions.py, tools/translate/bafbuild.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T09:00:00Z
---

# DS1 gap: OTHER registers left by an earlier script

**Proposed (agent, 2026-12-12)** by [gap-cond-register-leftovers](/tasks/gap-cond-register-leftovers.md), which resolved every register identity test with a fixed object and left these.

## Why
6 DS1 `condition: field of (...)` sites (13 lines) test gname[12] or gname[8] where no static value exists: they are assumed true or skip their body, so e.g. GPL 137@0x11c6 always shouts "Sound the alarm! Escaped prisoners!" from the prison doors (GPL 138), even when the register holds prisoner 29.

## Context
- GPL 137@0x11c6 (reached from GPL 138's door handlers 0x0022/0x004a/0x032a/0x035b/0x03d1, 7 dialogs), 0x1170/0x119e (NOORDERS handler 4444 on object 2145, DS2145.baf): gname[12] is whatever the last `SET_OTHER` anywhere left.
- GPL 137@0x10bc (4 BAFs): gname[8] after `GET_LOS(gname[12], name(-88)) == 0 && GET_LOS(.., name(-37)) == 0 && GET_LOS(.., name(-90)) == 0`: one of 88/37/90 by short-circuit (`translator-internals.md` "Engine-set OTHER": GET_LOS writes gname[8]).
- 46@0x0903 (gname[12]), 141@0x04de (gname[12].74), 26@0x0108 (gname[8].19 vs gname[5].19).

## Approach
1. Check in DSUN.EXE (yuan-ti dsun-exe-reference) whether `&&` short-circuits and whether handler entry resets 0x2c.
2. If gname[12] is plain VM state: each `SET_OTHER(<known object>)` also writes a global `DS_OTHER1` = object id; an identity test with no static value becomes `Global("DS_OTHER1","GLOBAL",id)`. Split the GET_LOS `&&` into its short-circuit cases for 0x10bc.
3. Scenario: the prison door alarm (GPL 138 → 137@0x11c6) with and without prisoner 29 in gname[12].

## Done when
The 6 sites leave the group (before/after from `tools/todo_summary.py ds1`), a scenario proves one, and the suite passes.
