---
type: task
title: 'Harness manual mode: visible check by the user'
description: 'The user runs harness.py read_orders --manual on the visible desktop, plays briefly, closes with Alt+F4, and confirms the report and archive appear.'
status: draft
task_state: needs-user
priority: 6
size: S
depends_on: [/tasks/harness-manual-mode.md]
touches: []
tags: [harness, testing, user-check]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T18:30:00Z
sources:
  - id: parent
    resource: /tasks/harness-manual-mode.md
    title: 'Harness: manual mode'
---

# Harness manual mode: visible check by the user

## Goal
Confirm `--manual` on the visible desktop, which agents may not use (`harness.visible_allowed`).

## Context
[Harness: manual mode](/tasks/harness-manual-mode.md) was checked on the hidden desktop only: WM_CLOSE (what Alt+F4 sends) ended the game, and the report came out PASS. A real Alt+F4 in a visible window was not tested. GemRB may handle the close request differently once the window has focus, for example by asking for confirmation.

## For the user
In a PowerShell window (from `D:\Downloads\gemrb\dsport`):
```
.venv/Scripts/python.exe tools/harness.py read_orders --manual
```
1. The game opens at the read_orders start (D1RG27). It stays open after 2+ minutes.
2. Press Alt+F4. The game closes, and the console prints `scenario read_orders: PASS ... end: manual, closed by the user` plus `(run archived to ...)`.

Answer: works / what went wrong. If Alt+F4 shows a GemRB quit prompt or the host hangs, file a fix task.

## Done when
The user confirms steps 1-2.

## Depends on
- [harness-manual-mode](/tasks/harness-manual-mode.md)
