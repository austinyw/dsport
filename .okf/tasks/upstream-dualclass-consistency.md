---
type: task
title: 'Upstream: make IsDualClassed agree with IsDualClassedDetailed, guard the remaining class lookups'
description: 'Pre-existing GUIScript gaps left out of pr-dualclass-lookup-guards: the non-verbose IsDualClassed says dual-classed where the detailed call says invalid; IsDualSwap and DualClass.py pass unchecked FindValue results to GetRowName.'
status: draft
task_state: rejected
rejected_reason: 'Not related to the port and not critical (user, 2026-12-06; user-answers-2026-12-06c)'
parent: upstream-dualclass-lookup-guards
priority: 9
size: S
depends_on: [/tasks/upstream-dualclass-lookup-guards-submit.md]
touches: []
tags: [upstream, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---
# Upstream: make IsDualClassed agree with IsDualClassedDetailed, guard the remaining class lookups

## Goal
Decide whether these pre-existing gaps are worth a follow-up GemRB PR once pr-dualclass-lookup-guards is reviewed.

## Context
`/code-review medium` on `pr-dualclass-lookup-guards` (2026-12-05) found, on upstream master 722720dd5 (`gemrb/GUIScripts`):
- `IsDualClassed` (non-verbose) returns 1 before the checks of `IsDualClassedDetailed`, so for an invalid combination (no second class in `MULTI`, unknown `MC_WAS`) `IsDualClassed` says dual-classed and the detailed call says single. `IsMultiClassed` and `LUCommon.GetNextLevels` use the non-verbose answer. Fixing it means `IsDualClassed` doing the lookups too (it is called often).
- `IsDualSwap`'s override path: `ClassText.FindValue ("CLASSID", ...)` -> `GetRowName` unchecked.
- `DualClass.py` (~line 201): `Classes.FindValue ("MULTI", ...)` -> `GetRowName` unchecked.
- Nits: an unknown kitted class and a skipped `MULTI` bit are not logged.
None affect the bundled games' data.

## Done when
Either a PR branch is staged per [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), or the user rejects it.
