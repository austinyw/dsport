---
type: task
title: 'Upstream PR: malformed BCS blocks with no condition or response set crash GameScript::Update'
description: 'CacheScript keeps a ResponseBlock whose ReadCondition or ReadResponseSet returned nullptr (missing CO/RS line), and GameScript::Update / EvaluateAllBlocks (non-testConditions path) dereference it.'
status: draft
task_state: done
priority: 5
size: S
depends_on: [/tasks/upstream-bcs-trigger-id-bounds.md]
touches: [gemrb-wt/pr-bcs-null-response-set]
tags: [gemrb, upstream, scripts, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T16:00:00Z
---

# Upstream PR: null condition / response set in malformed BCS

## Goal
A truncated or hand-edited BCS whose `CR` block lacks its `CO` or `RS` section is rejected or skipped at load, and never crashes at run time.

## Context
Found by `/code-review medium` on [upstream-bcs-trigger-id-bounds](/tasks/upstream-bcs-trigger-id-bounds.md) (2026-12-03), pre-existing. `GameScript::ReadResponseBlock` (ParseBCS.cpp) stores whatever `ReadCondition`/`ReadResponseSet` return, including nullptr; `GameScript::Update` (GameScript.cpp ~1877/1918) calls `rB->condition->Evaluate` and `rB->responseSet->Execute` unchecked, and `EvaluateAllBlocks` checks both only on its `testConditions` path (~1961 does not). That PR removed the one known way a well-formed file reached this (a too high trigger ID); a broken file still does. Fix candidates: skip/reject such blocks in `CacheScript` (log the script name) rather than null checks at every use. Test with `tools/gemrb_bcs_trigger_id_test.py`-style demo injection (drop the `RS` line). Same upstream workflow as other PR tasks, plus a `-submit` task.

## Progress (2026-12-03)
- **Branch** `pr-bcs-null-response-set` (`D:\Downloads\gemrb\gemrb-wt\pr-bcs-null-response-set`) on upstream/master a6e366082: one signed commit `2fdff3da0` `CacheScript: stop at a block without a condition or response set`. `CacheScript` (GameScript.cpp ~1842) drops a block whose condition or response set is null, logs `Script <name> has a block without a condition or response set, ignoring it and the rest of the script!` and stops reading (the stream is out of step after a missing section); earlier blocks are kept.
- **Test** `tools/gemrb_bcs_null_rs_test.py <install> <name> [rs|co]` (output `build/bcsnullrs/<name>/run.log`): appends to the demo's `ar0100.bcs` a control block (Global guard -> DayNight) and a `True()` block with its `RS` (or `CO`) section left out. Baseline install `gemrb-build\pr-bcs-trigger-id-bounds-install` (master + the unrelated ReadTrigger fix): both shapes exit 0xc0000005. Fix install `gemrb-build\pr-bcs-null-response-set-install`: both alive after 15s, error logged once, DayNight runs.
- clang-format 17 on the changed lines: clean; `tools/upstream_check.py lint`: 0 findings.
- Texts: `D:\Downloads\gemrb\pr-text\issue-bcs-null-response-set.md` / `pr-bcs-null-response-set.md`.
- **Review** (`/code-review medium`, 2026-12-03): no findings on the change. Pre-existing: the too high trigger ID findings are the [trigger ID PR](/tasks/upstream-bcs-trigger-id-bounds.md) (with it, such a block is no longer dropped; without it, the new check now logs and stops instead of crashing); EOF hang in `ReadResponse`, silent stop on a non-CR line, and a possible `actionflags` out-of-bounds read filed as [upstream-bcs-truncated-eof](/tasks/upstream-bcs-truncated-eof.md). Nit kept: `EvaluateAllBlocks`' null guard is now redundant but harmless.
- **Result:** done. Push and PR: [upstream-bcs-null-response-set-submit](/tasks/upstream-bcs-null-response-set-submit.md).
