---
type: task
title: 'Upstream: deleting one button unbinds every global hotkey on its key'
description: 'EventMgr::UnRegisterHotKeyCallback matches with FunctionTargetsEqual, which is true for any two method callbacks, so removing one button''s global hotkey removes all others on that key.'
status: draft
task_state: done
verify_none: 'investigation: a standalone stock-IWD repro tool (not part of the game, suite or harness) plus task and reference pages; run results recorded below'
parent: harness-ingame-press-await-driver
priority: 6
size: S
touches: [tools/gemrb_hotkey_unregister_test.py, .okf/engine/gemrb-facts.md]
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

## Result (2026-12-10)
Real, on master (`56871aa4a`) and v0.9.5: same code in both. Worth a PR (the harness works around it); filed the pair [upstream-hotkey-callback-identity](/tasks/upstream-hotkey-callback-identity.md) + [upstream-hotkey-callback-identity-submit](/tasks/upstream-hotkey-callback-identity-submit.md) as `proposed`. No existing upstream issue or PR (`gh search issues/prs --repo gemrb/gemrb hotkey`; #2559, IWD2 F4 on two buttons, is closed and not checked against this).
- Cause, sharper than the parent's note: `FunctionTargetsEqual` asks `target<fnType*>()` with `fnType` already `R(*)(ARGS...)`, so it asks for a pointer to a function pointer, which no stored callable is: it is `nullptr == nullptr` for every pair, free functions and lambdas included, so a button on Ctrl+F or Ctrl+Space would also unbind the engine's own fullscreen/console hotkeys.
- Reproduction: `tools/gemrb_hotkey_unregister_test.py <install> <name> same|other` on stock IWD (GOG) data, real posted `q` presses. Start.py loads GUICONN windows A and B, each with a new button and `SetHotKey(key, 0, True)`; press 1; closes B and loads C (MakeWindow deletes B); press 2.
  - `pr-dim-spoken-choices-install` (master + an unrelated DialogHandler fix), `same`: `pressed A` after press 1, nothing after press 2.
  - same build, `other` (B on `w`, control): `pressed A` after both presses.
  - `ship-install` (0.9.5 based), `same`: `pressed A` after press 1, nothing after press 2.
