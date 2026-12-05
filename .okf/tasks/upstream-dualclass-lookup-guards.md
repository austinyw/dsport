---
type: task
title: 'Upstream: guard IsDualClassedDetailed table lookups and drop its stray print'
description: 'Pre-existing robustness nits in GemRB GUICommon.IsDualClassedDetailed found by the dualclass-upstream-mr review: unchecked FindValue results, debug print, repeated GetRowName.'
status: draft
task_state: open
parent: dualclass-upstream-mr
priority: 9
size: S
depends_on: [/tasks/dualclass-upstream-mr-submit.md]
touches: []
tags: [upstream, gemrb, claude-only]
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

## Log
2026-12-05 (unattended worker): worth a PR. Branch `pr-dualclass-lookup-guards` in `D:\Downloads\gemrb\gemrb-wt\pr-dualclass-lookup-guards`, three commits on upstream/master 722720dd5 (0b3a112ea, a2fbcb1e7, 56b1db041):
1. `IsDualClassedDetailed: treat missing class table rows as invalid`: `None` checks after the three `FindValue` calls (first class -> invalid path, `MULTI` bit without a class row -> skipped, kitted class -> no match).
2. `IsDualClassedDetailed: log the invalid combination instead of printing it`: drops the `print`, puts the MC_WAS flags or first class and `MULTI` into the warnings, reuses `ClassName` for `SecondClassName`.
- Negative `MULTI` left out: no bundled table has one, and it is a separate data-validation change (not filed; low value).
- Tested with a stub harness (old vs new function, stub `GemRB`/`CommonTables`): valid cases identical, the three missing-row cases raised `TypeError` before and now return. No C++ touched, so no build or in-game run; `upstream_check.py lint` 0 findings; `git merge-tree` with `pr-dualclass-upstream-mr` (#2618) is clean. pycodestyle is not installed in the venv; checked the diff by hand for E1/E2xx (tabs, operator spacing).
- Texts: `D:\Downloads\gemrb\pr-text\issue-dualclass-lookup-guards.md`, `pr-dualclass-lookup-guards.md`. Submit step: [upstream-dualclass-lookup-guards-submit](/tasks/upstream-dualclass-lookup-guards-submit.md).
3. `IsWarrior: take the dual-class origin from IsDualClassedDetailed` (added after the review: `IsWarrior` repeated the unchecked `MC_WAS_ID` lookup, so the record sheet still raised). Stub-tested old vs new `IsWarrior`: same answers on valid data.
- `/code-review medium` on the branch: fixed the `IsWarrior` crash and the first warning's missing value; the rest (non-verbose `IsDualClassed` disagreeing on invalid data, unguarded lookups in `IsDualSwap` / `DualClass.py`, logging nits) is pre-existing and filed as [upstream-dualclass-consistency](/tasks/upstream-dualclass-consistency.md) (proposed). Lint 0 findings and merge with #2618 clean after the fixes.

Result: branch staged, texts written, submit step filed (needs-user).

Reopened (user, 2026-12-05): not pushed until the bug and the fix are verified for real, per "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). Check the evidence above against it: reproduce on a stock setup through the shipped code path with the real trigger, show the fix on that same path (before and after), record both here, rebase onto current upstream/master and rerun `tools/upstream_check.py lint`. If it cannot be verified, set `needs-user` asking for what is missing, or close it.
