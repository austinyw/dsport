---
type: task
title: 'Upstream: deleting one button unbinds every global hotkey on its key'
description: 'EventMgr::UnRegisterHotKeyCallback matches with FunctionTargetsEqual, which is true for any two method callbacks, so removing one button''s global hotkey removes all others on that key.'
status: draft
task_state: proposed
parent: harness-ingame-press-await-driver
priority: 6
size: S
touches: []
tags: [upstream, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T14:40:00Z
sources:
  - id: harness-ingame-press-await-driver
    resource: /tasks/harness-ingame-press-await-driver.md
    title: 'Make in-game press steps wait for the driver and the sentinel'
---

# Upstream: deleting one button unbinds every global hotkey on its key

## Goal
Decide whether to report/fix in GemRB that `EventMgr::UnRegisterHotKeyCallback` erases every callback registered on the key, not only the given one.

## Context
- Found in [harness-ingame-press-await-driver](/tasks/harness-ingame-press-await-driver.md) (master source): `FunctionTargetsEqual` (`core/Callback.h:22-26`) compares `lhs.target<fnType*>() == rhs.target<fnType*>()`; for a `METHOD_CALLBACK` (or any lambda) both are null, so it is true for any two button callbacks. `Button::UnregisterHotKey` (destructor, `SetHotKey`) therefore unbinds every other button's global hotkey on that key (`core/GUI/EventMgr.cpp:341-352`). See gemrb-facts, "Deleting a button with a global hotkey".
- The harness works around it (one sentinel at a time). A stock GUIScript case: two windows each with a `SetHotKey(..., True)` button on one key; closing one window disables the other's key once GemRB deletes the closed window (next `MakeWindow`).

## Approach
Check 0.9.5 and current master; build a stock reproduction (no dsport data) per the upstream verify rules; check GemRB issues for an existing report; then, if real, a fix that compares the callback identity properly (e.g. store an id/handle per registration and unregister by it).

## Done when
A reproduction on stock GemRB exists and the fix or report is drafted as an upstream PR task pair, or the task records why it is not worth it.
