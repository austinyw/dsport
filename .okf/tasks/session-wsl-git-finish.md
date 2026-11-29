---
type: task
title: 'Use WSL git for session.py finish merges when launched from WSL'
description: 'Detect WSL / Antigravity in tools/session.py and delegate main-checkout merges and board commits during finish to wsl.exe git so SSH commit signing uses the WSL wrapper.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [tools/session.py, GEMINI.md]
tags: [workflow, worktrees, session, tooling]
generated:
  by: antigravity/gemini
  at: 2026-11-29T21:35:00Z
---

# Use WSL git for session.py finish merges when launched from WSL

## Goal
When `tools/session.py finish` runs via Windows `.venv/Scripts/python.exe` invoked from WSL (Antigravity), merge and board commits in the main checkout should use WSL `git` (`wsl.exe git`) so they sign with WSL's SSH signing wrapper instead of Windows `git.exe`, while leaving native Windows sessions (Claude Code) unchanged.

**Result (2026-11-29):** Added `_launched_from_wsl()` (checks `_is_wsl()`, `ANTIGRAVITY_AGENT`, and the Win32 ancestor process chain for `wsl.exe`/`wslhost.exe`) and `git(..., wsl=...)` to `tools/session.py`; `finish()` now passes `wsl=use_wsl_git` for main-checkout merge/commit/board steps while keeping worktree inspection and removal on Windows `git.exe`. Documented signed worktree commits and `finish` WSL delegation in `GEMINI.md`. Verified `_launched_from_wsl()` detection, signed `wsl.exe git` commit from Windows Python, and `okf_tasks.py --check`.

## Context
- `tools/session.py` (especially `git()`, `_is_wsl()`, and `finish()`).
- `GEMINI.md` and [Task workflow](/project/task-workflow.md).

## Approach
1. Add `_launched_from_wsl()` to `tools/session.py` using stdlib `ctypes` (`CreateToolhelp32Snapshot`) on Windows so WSL interop is detected even when `WSLENV` does not forward `WSL_DISTRO_NAME` or `ANTIGRAVITY_AGENT`.
2. Add `wsl=False` to `git()` to invoke `wsl.exe git` on `nt` when requested.
3. Pass `wsl=_launched_from_wsl()` to the main-checkout merge/commit calls in `finish()`.
4. Document the behaviour and signed worktree commits in `GEMINI.md`.

## Done when
- `_launched_from_wsl()` returns `True` when `.venv/Scripts/python.exe` is invoked from WSL and `git(..., wsl=True)` produces a signed commit via WSL `git`.
- Native Windows invocations without `wsl.exe`/`wslhost.exe` ancestors continue using normal `git`.
- `tools/okf_tasks.py --check` passes.

## Depends on
- Nothing.
