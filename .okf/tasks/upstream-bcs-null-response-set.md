---
type: task
title: 'Upstream PR: malformed BCS blocks with no condition or response set crash GameScript::Update'
description: 'CacheScript keeps a ResponseBlock whose ReadCondition or ReadResponseSet returned nullptr (missing CO/RS line), and GameScript::Update / EvaluateAllBlocks (non-testConditions path) dereference it.'
status: draft
task_state: open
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
