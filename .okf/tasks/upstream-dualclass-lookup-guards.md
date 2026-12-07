---
type: task
title: 'Upstream: guard IsDualClassedDetailed table lookups and drop its stray print'
description: 'Pre-existing robustness nits in GemRB GUICommon.IsDualClassedDetailed found by the dualclass-upstream-mr review: unchecked FindValue results, debug print, repeated GetRowName.'
status: draft
task_state: done
parent: dualclass-upstream-mr
priority: 9
size: S
depends_on: [/tasks/dualclass-upstream-mr-submit.md]
touches: []
verify_none: upstream GemRB GUIScript fix, checked by the stock BG2:EE run in the log; the branch only adds two standalone test tools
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

2026-12-05 (unattended worker, verified for real):
- **Real data:** [`tools/scan_mc_was_cre.py`](../../tools/scan_mc_was_cre.py) scan of every stock CRE V1.0 (chitin.key BIFFs + override): BG:EE 2253, IWD:EE 1062, IWD 0: none with more than one `MC_WAS` bit; BG2:EE 4735: 19 with flags 0x1f8 (all six bits, Kuo-toa set: `UDPRINCE`, `KUOPRI01`, `UDKUO02`, `GORKUO03` cleric/thief; `ELEKUO02`, `KUOWHI01`, `GORKUO05` fighter/thief; the rest single-class, which `HasMultiClassBits` stops early). No `classes.2da` row has `MC_WAS_ID` 0x1f8.
- **Run:** [`tools/gemrb_dualclass_bg2ee_test.py`](../../tools/gemrb_dualclass_bg2ee_test.py) (copy of the BG:EE template): GemRB `pr-bik-msvc-ldexpf-install` (its `GUICommon.py` is byte-identical to upstream/master e4bb74900) on the stock BG2:EE install, new game, `CreatePlayer("UDPRINCE", 1|0x8000)`, select it, `GUIREC.OpenRecordsWindow()`, `GUIINV.OpenInventoryWindow()`. Before (master's GUIScripts): 14 tracebacks in 25 s, `TypeError` from `IsDualClassedDetailed` on every portrait update (`PortraitWindow.SetIcons` -> `LUCommon.CanLevelUp`) and from `GUIREC.GetClassTitles` -> `GetActorClassTitle`; the record window never opens. After (same run, the branch's `GUICommon.py`): 0 tracebacks, records and inventory opened, 22 x `Invalid dualclass combination (MC_WAS 504)` warnings.
- **Caveat for the user:** the file and the code path are stock, but these Kuo-toa never join the party in normal play; the run puts one in with `CreatePlayer` (as the console, a mod, or an EE save import would). The fix also only turns a crash into one warning per portrait update (log noise, as the old `print` was).
- Rebased onto upstream/master e4bb74900 (#2618 is merged): 29b6399d6, 3211a2bbe, 4b47b0955, all signed (`G`); `upstream_check.py lint` 0 findings. PR and issue texts now give the BG2:EE reproduction instead of a save-editor one.

Result: verified on stock BG2:EE data, before and after; ready for [upstream-dualclass-lookup-guards-submit](/tasks/upstream-dualclass-lookup-guards-submit.md), where the user decides whether a creature that only joins by console counts as the real trigger.

2026-12-06 (unattended worker, verifier fail 1 fixed): added `verify_none` (the branch only adds two standalone tools under `tools/`, which is why the gate wants receipts). Merged main (172 commits behind; kept both new `gemrb-facts.md` lines, regenerated the board), rebuilt DS1 and DS2 in the worktree. `harness.py --all --retry 2`: 136/136 passed. `harness.py --all --ds2 --retry 2`: 19/20; ds2_allegiance, ds2_faction_staged and ds2_journal_end failed in parallel and passed on rerun; ds2_death_give failed all 3 tries (D2RG44 load time, pitfalls.md:87), which main's own DS2 baseline of 03:26 also fails ([baseline-regression-2026-12-06-1](/tasks/baseline-regression-2026-12-06-1.md)), so the gate accepts it as main's failure. Before the merge the same three scenarios failed on the stale branch too.

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: son): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all` in the worktree (after its build), commit, then finish again ds2: no suite receipt (D:\Downloads\gemrb\dsport\.claude\worktrees\upstream-dualclass-lookup-guards\build\receipt-ds2.json): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all --ds2` in the worktree (after its build), commit, then finish again task upstream-dualclass-lookup-guards has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - `pr-dualclass-lookup-guards` has 3 signed (`G`) commits on top of upstream/master e4bb74900, `upstream_check.py lint` gives "0 finding(s)", and my own BG2:EE run went from 14 TypeError tracebacks with master's GUICommon.py to 0 tracebacks with the branch's (records and inventory opened, 22 "Invalid dualclass combination (MC_WAS 504)" warnings).
- check-scenarios: n/a - the branch adds or changes no file under tests/scenarios/; the change is upstream GUIScript code checked by the BG2:EE run above.
- check-loosened: n/a - `git diff main...HEAD --name-status` lists no file under tests/.
- check-todo-delta: n/a - this is an upstream GemRB GUIScript fix, not a translator task.
- check-followups: pass - the branch only edits the submit task's log and index.md, and the follow-up upstream-dualclass-consistency was already on main (70a8c52) and covers other functions, not this task's "Done when".
