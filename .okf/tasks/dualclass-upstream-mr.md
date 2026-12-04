---
type: task
title: 'Offer the IsDualClassed bit-scan fix to GemRB upstream'
description: 'GUICommon.IsDualClassed scans multi-class bits 1..15 only; DSCharGenRules monkey-patches it with a 40-line copy so the psionicist (bit 21) is found. Fix it upstream, then drop the copy.'
status: draft
task_state: done
priority: 7
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSCharGenRules.py, gemrb/GUIScripts/darksun/Game.py]
tags: [upstream, gemrb, chargen, audit, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-30T12:00:00Z
---

# Offer the IsDualClassed bit-scan fix to GemRB upstream

**Upstream workflow (user decision, 2026-12-01):** do the change, test it, and commit it on `pr-<slug>` ready to push to `origin` (`austinyw/gemrb`), with the adversarial self-review in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Perfect commits"). Then set `needs-user`: the user pushes and opens the PR.


## Goal
Remove dsport's runtime patch of a shared GemRB GUIScript by fixing the bug at its source.

**Result (2026-12-04):** `pr-dualclass-upstream-mr` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-dualclass-upstream-mr`) has one signed commit a48314f85 on upstream/master 722720dd5, `IsDualClassedDetailed: scan all set bits of the class MULTI mask`: `for i in range (1, Multi.bit_length () + 1)` (keeps the `for ... else`). A stub-table test (old vs new function) gives identical results for every class pair below 16 and finds fighter->ID 22 only with the fix; bundled `classes.2da` MULTI masks stop at bit 12 (bg2ee `CLERIC_RANGER` 2052). `upstream_check.py lint` 0 findings; pycodestyle's selected rules checked by hand (not installed). No C++ build or unit-test run: GUIScript-only change. Texts: `D:\Downloads\gemrb\pr-text\{issue,pr}-dualclass-upstream-mr.md`. Push/open: [dualclass-upstream-mr-submit](/tasks/dualclass-upstream-mr-submit.md); removing the dsport copy after a release: [dualclass-drop-guicommon-patch](/tasks/dualclass-drop-guicommon-patch.md) (proposed).

**`/code-review medium` (2026-12-04):** one "important" finding, not taken: a MULTI bit above 15 whose class ID has no ClassText row would now raise in `GetRowName (None)`. Not a regression: the old loop raises the same way for an unmatched bit below 16, and a MULTI bit claims that class exists; guarding it is a separate change. Pre-existing findings (unchecked `MC_WAS_ID` lookup, stray `print`, repeated `GetRowName`, negative MULTI) went to [upstream-dualclass-lookup-guards](/tasks/upstream-dualclass-lookup-guards.md) (proposed).

## Context
Found by [review-gemini-work-claude](/tasks/review-gemini-work-claude.md) (commit c46a2b6). `D:\Downloads\gemrb\gemrb-wt\ship\gemrb\GUIScripts\GUICommon.py:422` loops `for i in range (1,16)`. `DSCharGenRules._IsDualClassedDS` copies the whole function with an unbounded loop over `Multi`, and `PatchGUICommon()` (run on import and from `Game.py`) assigns it to `GUICommon.IsDualClassed`. The copy will drift from upstream. Follow [GemRB upstream MRs](/reference/gemrb-upstream-mrs.md).
- Upstream status: Still unfixed on master (`range (1,16)` in `IsDualClassedDetailed`), but `GUICommon.py` was reworked 2026-03-31 to 04-01: write the fix against master, not the shipped b33f0e7 (check 2026-12-01, [check-gemrb-prs](/tasks/check-gemrb-prs.md)).

## Approach
In `..\gemrb`, branch and change the loop to scan every set bit of `Multi` (`while (1 << (i - 1)) <= Multi`), then stage it as an MR. Once a GemRB release has it, delete `_IsDualClassedDS`, `PatchGUICommon` and `Game.FixGUICommon`.

## Done when
An upstream MR branch exists and its link is recorded here. The dsport copy is removed once the fix ships, and `chargen_rules` passes without the patch.

## Depends on
- None

## User decision (2026-12-04)
**Yes: do it.** Stage the fix on `pr-dualclass-upstream-mr` against upstream master as the Upstream workflow above says, then file the `-submit` task (needs-user) for the push.

## Waiting on the user (2026-12-02, superseded)
The user set every upstream MR task to needs-user: they take these up themselves. Workers leave it alone; reopen only when the user says so.
