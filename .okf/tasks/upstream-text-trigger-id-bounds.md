---
type: task
title: 'Upstream PR: text-compiled triggers index triggerflags without a MAX_TRIGGERS check'
description: 'ParseText.cpp GenerateTriggerCore/GenerateTrigger read triggerflags[triggerID] for an ID from trigger.ids with no bounds check; InitializeIEScript only logs and skips IDS entries >= 300, which stay findable by name.'
status: draft
task_state: done
priority: 5
size: XS
depends_on: [/tasks/upstream-bcs-trigger-id-bounds.md]
touches: [gemrb-wt/pr-bcs-trigger-id-bounds]
tags: [gemrb, upstream, scripts, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T16:00:00Z
---

# Upstream PR: bounds check for text-compiled trigger IDs

## Goal
`GenerateTriggerCore` (ParseText.cpp ~341-343) and `GenerateTrigger` (~488) never index `triggerflags` with an ID of `MAX_TRIGGERS` or more.

## Context
Found by `/code-review medium` on [upstream-bcs-trigger-id-bounds](/tasks/upstream-bcs-trigger-id-bounds.md) (2026-12-03), pre-existing. A (modded) trigger.ids entry whose value & 0x3fff is >= 300 is logged "too high, ignoring" by `InitializeIEScript`, but stays in `triggersTable`, so `FindString` in `GenerateTrigger` finds it and the flags reads go out of bounds (dialog triggers, `EvaluateString`). Smallest fix: treat such an ID as an invalid trigger in `GenerateTrigger` (log and return nullptr, as for an unknown name). Could be a second commit on `pr-bcs-trigger-id-bounds` if that PR is still open, else its own branch. Test: demo with an added `0x0200 Foo()` line in `override/trigger.ids` and a dialog or `EvaluateString("Foo()")`, in an STL-hardened build (`CL=/D_MSVC_STL_HARDENING=1`).

## Progress (2026-12-03)
- **Branch** `pr-text-trigger-id-bounds` (`D:\Downloads\gemrb\gemrb-wt\pr-text-trigger-id-bounds`), own branch on upstream/master a6e366082 (the `pr-bcs-trigger-id-bounds` PR is not pushed yet and its submit task expects one commit): signed `3e693993e` `GenerateTrigger: reject trigger.ids entries with a too high ID`. The check sits in `GenerateTrigger` right after `FindString`, so neither `GenerateTriggerCore` nor line ~488 sees such an ID; callers already handle nullptr (DLGImporter skips the trigger, `EvaluateString` returns 0).
- **Test** `tools/gemrb_text_trigger_id_test.py <install> <name> [trigger]` (output `build/texttrigtest/<name>/run.log`): adds `0x0200 Foo()` to the demo's trigger.ids and, via a copied GUIScripts (`GUIScriptsPath`), runs `GemRB.EvaluateString` for a control (`Global(...)`) and `Foo()` one round after `EnterGame` (in `EnterGame` itself the area is not loaded yet and `EvaluateString` crashes on the null area, 0xc0000005: a test artifact, not this bug). Unfixed hardened install (`pr-bcs-trigger-id-bounds-install`): control True, then exits 0xc0000409 right after "Compiling: 'foo()'".
- clang-format 17 on the changed lines: clean; `tools/upstream_check.py lint`: 0 findings.
- Texts: `D:\Downloads\gemrb\pr-text\issue-text-trigger-id-bounds.md` / `pr-text-trigger-id-bounds.md`.
- Fixed hardened install `pr-text-trigger-id-bounds-install` (`CL=/D_MSVC_STL_HARDENING=1`, SDL2 + OpenGL per CMakeCache): alive after 15s; control True; `Foo()` logs "Unsupported (too high) scripting trigger: 'foo()'" and returns False.
- **Review** (`/code-review medium`, 2026-12-03): no bug in the change. Kept as is: the check stays in `GenerateTrigger` (`GenerateTriggerCore`'s only caller; there it also covers the read at ~488 and keeps the "unknown trigger" error path); no unit test added (upstream has no GameScript parser tests to extend, and `Test_gemrb_core` fails locally, [gemrb-ctest-local](/tasks/gemrb-ctest-local.md)). Filed the pre-existing `"!foo"` over-read as [upstream-text-trigger-negate-no-paren](/tasks/upstream-text-trigger-negate-no-paren.md).
- **Result:** done. `pr-text-trigger-id-bounds` = signed `3e693993e` on upstream/master; texts in `D:\Downloads\gemrb\pr-text\`. Upstream issues/PRs not searched. Push and PR: [upstream-text-trigger-id-bounds-submit](/tasks/upstream-text-trigger-id-bounds-submit.md).
