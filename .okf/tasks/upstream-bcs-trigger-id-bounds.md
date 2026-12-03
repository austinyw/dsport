---
type: task
title: 'Upstream PR: ReadTrigger reads triggerflags before the MAX_TRIGGERS check'
description: 'ParseBCS.cpp ReadTrigger indexes triggerflags[tR->triggerID] (TF_HAS_OBJECT) before checking triggerID >= MAX_TRIGGERS, so a corrupt or modded BCS trigger ID past 300 reads past the array.'
status: draft
task_state: done
priority: 4
size: XS
depends_on: []
touches: [gemrb-wt/pr-bcs-trigger-id-bounds]
tags: [gemrb, upstream, scripts, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T14:00:00Z
---

# Upstream PR: ReadTrigger bounds check order

## Goal
`ReadTrigger` (`gemrb/core/GameScript/ParseBCS.cpp`, around line 127-136 on upstream/master) never indexes `triggerflags` with an ID of `MAX_TRIGGERS` or more.

## Context
Found by `/code-review medium` on [upstream-next-trigger-object-ids](/tasks/upstream-next-trigger-object-ids.md) (2026-12-03), pre-existing: after `tR->triggerID &= 0x3fff`, line ~131 does `triggerflags[tR->triggerID] & TF_HAS_OBJECT` and only line ~136 rejects `triggerID >= MAX_TRIGGERS` (300). A BCS with trigger `16000` reads `triggerflags[16000]` (UB). Fix: move the bounds check above the flags read. Check `ParseText.cpp` (~line 488) does the same safely. Same upstream workflow as other PR tasks (own `pr-<slug>` worktree on `upstream/master`, a BCS with a bad ID to show no crash/ASan if possible, `/code-review medium`, lint, issue + PR texts, plus a `-submit` task). Small enough to fold into another GameScript PR if one is open.

## Progress (2026-12-03)
- **Branch** `pr-bcs-trigger-id-bounds` (`D:\Downloads\gemrb\gemrb-wt\pr-bcs-trigger-id-bounds`) on upstream/master a6e366082: one signed commit `ReadTrigger: keep triggers with a too high ID instead of dropping them`.
- **The task's planned fix was not enough.** Moving the bounds check above the flags read (first try) still crashed (0xc0000005): `ReadTrigger` returning nullptr makes `ReadCondition` end the condition, the rest of it stays in the stream, `ReadResponseSet` sees `CO`/`TR` instead of `RS` and returns nullptr, and `GameScript::EvaluateBlock` (GameScript.cpp ~1918) dereferences the null response set. So the old "discard invalid triggers, so they won't cause a crash" never worked. Fix: keep the trigger and skip only the flags lookup for IDs >= MAX_TRIGGERS; `Trigger::Evaluate` already logs "Corrupted (too high) trigger code" and returns false.
- **ParseText.cpp** (text triggers, line ~343 and ~488) also indexes `triggerflags` by an ID from trigger.ids without a bounds check, but `InitializeIEScript` already rejects IDS entries >= 300 with an error, and the IDS is game data, not a per-script input; left alone.
- **Test** `tools/gemrb_bcs_trigger_id_test.py <install> <name> [id]` (output `build/bcstrigtest/<name>/run.log`): appends to the demo's `ar0100.bcs` a control block (Global guard -> DayNight) and a block whose trigger is 16000. Install built with STL bounds checks: env `CL=/D_MSVC_STL_HARDENING=1` for `gemrb_build.py` (MSVC 14.44 refuses the old `_CONTAINER_DEBUG_LEVEL` with STL1006). Upstream master: exits 0xc0000409 (std::array bounds check) while loading the script. With the fix: alive after 15s, DayNight runs, the bad block logs the error each round and never fires. Control with a valid id (16419, True()): alive, Wait fires.
- clang-format 17 on the changed lines: clean; `tools/upstream_check.py lint`: 0 findings.
- **Review** (`/code-review medium`, 2026-12-03): kept as is, said in the commit and PR: the error is logged on each evaluation, and a negated bad trigger is false (both as for an unhandled trigger in `Trigger::Evaluate`; the old code crashed instead). Filed: [upstream-bcs-null-response-set](/tasks/upstream-bcs-null-response-set.md) (other malformed BCS still give a null response set) and [upstream-text-trigger-id-bounds](/tasks/upstream-text-trigger-id-bounds.md) (ParseText bounds).
- **Result:** done. `pr-bcs-trigger-id-bounds` = signed `3ac1e77d3` on upstream/master; texts `D:\Downloads\gemrb\pr-text\issue-bcs-trigger-id-bounds.md` / `pr-bcs-trigger-id-bounds.md`. Upstream issues/PRs not searched (`gh` not used here). Push and PR: [upstream-bcs-trigger-id-bounds-submit](/tasks/upstream-bcs-trigger-id-bounds-submit.md).
