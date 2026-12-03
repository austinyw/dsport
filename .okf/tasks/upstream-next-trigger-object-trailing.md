---
type: task
title: 'Upstream nit: warn on a condition ending in NextTriggerObject; point comments at Condition::AddTrigger'
description: 'A BCS or dialog condition whose last trigger is NextTriggerObject drops the pending object silently; the trigger table and TF_NEXT_OBJECT comments still say it is handled inline / when reading the condition.'
status: draft
task_state: done
priority: 2
size: S
depends_on: [/tasks/upstream-next-trigger-object-text.md]
touches: [gemrb-wt/pr-next-trigger-object-text]
tags: [gemrb, upstream, scripts, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
---

# Upstream nit: trailing NextTriggerObject warning and comments

**Result (2026-12-03):** done, folded into `pr-next-trigger-object-text` by amending its commit: now signed `a65526d71` (was 4db9627b3) on 662f59446. `ReadCondition` and `DLGImporter::GetCondition` warn "Condition ends with NextTriggerObject, ignoring it." when a pending object is left after the loop; the trigger table and `TF_NEXT_OBJECT` comments name `Condition::AddTrigger`. Rebuilt (`pr-next-trigger-object-text-install`); `tools/gemrb_next_trigger_object_text_test.py` gained a state `Range(Player1,1) NextTriggerObject(Player1)`: one DLGImporter warning, Range with Sender AR0100, and the `NextTriggerObject(Player1) Range` state still runs with PROTAGON and opens the dialog. clang-format 17 clean on the changed lines, `upstream_check.py lint --base 662f59446` 0 findings. PR text (`D:\Downloads\gemrb\pr-text\pr-next-trigger-object-text.md`) and the submit task's hash updated.

## Goal
A condition that ends with NextTriggerObject logs a warning (malformed script or dialog), and the comments on the `nexttriggerobject` trigger table entry (`GameScript.cpp` ~305) and `TF_NEXT_OBJECT` (`GameScript.h`) name `Condition::AddTrigger`.

## Context
- Nits from `/code-review medium` on [upstream-next-trigger-object-text](/tasks/upstream-next-trigger-object-text.md) (2026-12-03). After the loop in `ReadCondition` (ParseBCS.cpp) and `DLGImporter::GetCondition`, the caller's `nextTriggerObject` may still be set; nothing reports it. Pre-existing for BCS (the old code dropped it too).
- Small: best folded into `pr-next-trigger-object-text` as a fixup before it is pushed (check [upstream-next-trigger-object-text-submit](/tasks/upstream-next-trigger-object-text-submit.md) has not run yet), otherwise drop it as not worth its own PR.

## Done when
Folded into the branch (rebuilt, `tools/gemrb_next_trigger_object_text_test.py` rerun, clang-format clean), or dropped with a reason.
