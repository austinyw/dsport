---
type: task
title: 'Upstream PR: unregister only the given global hotkey callback'
description: 'Fix EventMgr::UnRegisterHotKeyCallback (and check Window::UnRegisterHotKeyCallback) so deleting or rebinding one button removes only its own hotkey, not every callback on the key; reproduced on stock IWD with master and 0.9.5.'
status: draft
task_state: done
parent: upstream-hotkey-unregister-all
priority: 6
size: M
touches: []
tags: [upstream, gemrb, claude-only]
verify_none: upstream GemRB change only; no dsport game, tool or scenario touched
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
sources:
  - id: upstream-hotkey-unregister-all
    resource: /tasks/upstream-hotkey-unregister-all.md
    title: 'Upstream: deleting one button unbinds every global hotkey on its key'
---

# Upstream PR: unregister only the given global hotkey callback

## Goal
A GemRB PR (branch `pr-hotkey-callback-identity`, own worktree from `upstream/master`) whose fix makes `EventMgr::UnRegisterHotKeyCallback` erase only the registration being removed, with issue and PR texts in `D:\Downloads\gemrb\pr-text\`, following the [GemRB upstream PR checklist](/reference/gemrb-upstream-checklist.md).

## Port reason
The harness works around it (one sentinel hotkey at a time, [harness-ingame-press-await-driver](/tasks/harness-ingame-press-await-driver.md)); any DS window that closes with a global-hotkey button silently kills other windows' global hotkeys on that key.

## Context (from [upstream-hotkey-unregister-all](/tasks/upstream-hotkey-unregister-all.md))
- Cause: `FunctionTargetsEqual` (`core/Callback.h`) compares `target<fnType*>()`, where `fnType` is already the function-pointer type, so it asks for a pointer-to-function-pointer that no stored callable has: both sides are always `nullptr` and it is true for any two callbacks (method binds, lambdas and free functions alike). `UnRegisterHotKeyCallback` (`core/GUI/EventMgr.cpp:341-352`) therefore erases every callback on the key, including the engine's own (`WindowManager` Ctrl+F / grab, `Interface` Ctrl+Space console) if a button shares the key. Same code in v0.9.5 and master `56871aa4a`.
- `Window::UnRegisterHotKeyCallback` (`core/GUI/Window.cpp:646`) uses the same comparison on its one-per-key map: check whether a button can remove another button's window hotkey there too, and fix it in the same PR only if it is the same cause.
- Fix idea (choose the smallest that GemRB maintainers would take): let `RegisterHotKeyCallback` return an id/handle (as `RegisterEventMonitor` returns a `TapMonitorId`) that `Button` stores and unregisters by; or make the comparison real. Do not change `FunctionTargetsEqual`'s other users without checking them (`git grep FunctionTargetsEqual`).
- Reproduction: `tools/gemrb_hotkey_unregister_test.py <install> <name> same|other` (stock IWD data, a throwaway `iwd/Start.py`, real posted `q` key presses). Bug: `same` logs `pressed A` only for press 1; `other` (control) logs it for both. Seen on `pr-dim-spoken-choices-install` (master + an unrelated DialogHandler fix) and `ship-install` (0.9.5 based). The PR must show before/after on a clean master build and its fix build with this same trigger, and build with `-DUSE_TESTS=ON` (a unit test for EventMgr hotkeys if the test tree has a place for it).

## Done when
The commit is reviewed (`/code-review medium <target>`), lint/clang-format clean, verified before/after for real, the texts are drafted, and [upstream-hotkey-callback-identity-submit](/tasks/upstream-hotkey-callback-identity-submit.md) is ready for the user.

## Work log (2026-12-10)
- Fix: `RegisterHotKeyCallback` (EventMgr and Window) returns a `HotKeyId` (0 = refused); `Button` stores it in `hotKey.id` and unregisters by id; `FunctionTargetsEqual` (no other users, `git grep`) removed. Window: same cause (its one-per-key map erased whatever was on the key), fixed the same way. Commit `4cb6dabab` on `pr-hotkey-callback-identity` from upstream/master `56871aa4a`.
- Before (clean master build `pr-hotkey-callback-identity-before-install`): `same` = press 1 `pressed A`, press 2 nothing; `other` = `pressed A` both. After (`pr-hotkey-callback-identity-install`): `same` and `other` both log `pressed A` on both presses.
- `-DUSE_TESTS=ON`, `gemrb_build.py --only test`: 286 passed (284 before + 2 new `EventMgrTest`), 0 failures. clang-format 17: 0 replacements on every changed line and the new test; `upstream_check.py lint`: 0 findings.
- Texts: `D:\Downloads\gemrb\pr-text\issue-hotkey-callback-identity.md`, `pr-hotkey-callback-identity.md`.
- `/code-review medium` on the commit: no new bugs; finding 1 (pre-existing stale `hotKey` after unregister, made reachable by the separate EventMgr/Window id counters) fixed by resetting `hotKey` in `Button::UnregisterHotKey` (amended, now `4cb6dabab`; rebuilt, 286 tests pass, `same` repro logs `pressed A` on both presses). The other findings (local hotkeys not unregistered in `~Button`, dispatch while callbacks mutate the maps, null `window`) are pre-existing and outside the port's scope: no task.

Result: PR commit `4cb6dabab` on `pr-hotkey-callback-identity`, verified before/after on stock IWD, reviewed, texts drafted; the submit task is ready for the user.
