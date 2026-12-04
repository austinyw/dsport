---
type: task
title: 'Upstream: guard IsDualClassedDetailed table lookups and drop its stray print'
description: 'Pre-existing robustness nits in GemRB GUICommon.IsDualClassedDetailed found by the dualclass-upstream-mr review: unchecked FindValue results, debug print, repeated GetRowName.'
status: draft
task_state: proposed
parent: dualclass-upstream-mr
priority: 9
size: S
depends_on: [/tasks/dualclass-upstream-mr-submit.md]
touches: []
tags: [upstream, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---
# Upstream: guard IsDualClassedDetailed table lookups and drop its stray print

## Goal
Decide whether these are worth a separate small GemRB PR (they do not affect Dark Sun or the bundled games' data).

## Context
`/code-review medium` on `pr-dualclass-upstream-mr` (2026-12-04) found, in `gemrb/GUIScripts/GUICommon.py` `IsDualClassedDetailed` on upstream master 722720dd5, all pre-existing:
- `FindValue ("MC_WAS_ID", DualedFrom)` and `FindValue ("CLASSID", i)` results go to `GetRowName` unchecked; a table without the matching row raises instead of taking the "Invalid dualclass combination" path (`GetClassRowName` does check for `None`).
- The invalid path has a bare `print(DualedFrom, Multi, ...)` next to its `GemRB.Log`.
- `SecondClassName` repeats `GetRowName (ClassIndex)` already in `ClassName`.
- A negative `MULTI` in `classes.2da` is not rejected.

## Done when
Either a PR branch with the guards is staged per [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), or the user rejects it.
