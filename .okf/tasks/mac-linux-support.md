---
type: task
title: 'Mac and Linux: what the port needs'
description: 'Work out what the port needs on macOS and Linux: GemRB itself builds there, but our install, build and test tools may be Windows-only, and the end user runs them to port their own copy of the game.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/install.py, tools/paths.py, .okf/project/]
tags: [platform, install]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T16:30:00Z
---

# Mac and Linux: what the port needs

## Goal
A written answer to "will this work on Mac and Linux?", backed by an audit of the tools, and tasks for the gaps.

Result: yes, the game needs no porting; install/build need three small fixes (GemRB layout, file-name case, encodings/requirements), the harness stays Windows-only. Audit and answer in [platform-support](/project/platform-support.md); the Linux trial was blocked (WSL would not start) and moved to multi-platform-builds.

## Context
- The game side is converted data plus GUIScripts (Python) run by GemRB, which builds on macOS and Linux: that part should need no porting.
- The tools are the open question. The port is a conversion the end user runs on their own Dark Sun files (`tools/install.py`, `tools/build_game.py`), so those must work on the user's OS. Known Windows-only parts: `harness.py` (Win32 CreateProcess, hidden desktops, `gemrb.exe`), `run_capture.ps1`, `.venv/Scripts/python.exe` paths, the `gemrb-win32` folder layout, CRLF and path-separator assumptions.
- The harness is a developer tool and may stay Windows-only; install and build should not.

## Approach
1. grep the tools for `win32`, `windll`, `.exe`, backslash paths and hard-coded paths; list each with the fix it needs.
2. Agree with the user which tools must run where (end-user install vs developer harness).
3. If possible, try install + build under WSL or a Linux container against a Linux GemRB build.

## Done when
The audit and the answer are in the bundle, and the porting work is split into tasks.

## Depends on
- Nothing.
