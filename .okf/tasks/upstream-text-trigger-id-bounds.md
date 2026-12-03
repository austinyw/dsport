---
type: task
title: 'Upstream PR: text-compiled triggers index triggerflags without a MAX_TRIGGERS check'
description: 'ParseText.cpp GenerateTriggerCore/GenerateTrigger read triggerflags[triggerID] for an ID from trigger.ids with no bounds check; InitializeIEScript only logs and skips IDS entries >= 300, which stay findable by name.'
status: draft
task_state: open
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
