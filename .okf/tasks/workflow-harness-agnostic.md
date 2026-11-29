---
type: task
title: 'Make the session and task workflow harness-agnostic'
description: 'Remove Claude Code-specific assumptions (worktree path, EnterWorktree/ExitWorktree/TaskStop, CLAUDE.md-only links, Git Bash idioms) from tools/session.py, agent instruction files, and OKF workflow docs so any agent harness can work on dsport.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/session.py, tools/paths.py, tools/okf_tasks.py, .gitignore, CLAUDE.md, GEMINI.md, AGENTS.md, .okf/index.md, .okf/project/task-workflow.md, .okf/project/working-rules.md, .okf/project/resume.md, .okf/ideas/inbox.md, .okf/tasks/session-finish-half-removed.md]
tags: [workflow, worktrees, session, tooling]
generated:
  by: antigravity/gemini
  at: 2026-11-28T23:54:00Z
---

# Make the session and task workflow harness-agnostic

## Goal
Any coding-agent harness (Antigravity, Claude Code, Codex, etc.) can follow the dsport session loop, worktree claims, OKF workflow, and shell conventions without hitting Claude-specific tool names, paths, shell assumptions, or drifting instruction files.

**Result (2026-11-28):** Moved shared rules into `AGENTS.md` with thin harness shims in `CLAUDE.md` (Windows PowerShell CLI) and tracked `GEMINI.md` (WSL under Windows); added `paths.local_path`/`paths.VENV` so WSL Linux `python3` reads Windows claims and `.git` pointers; updated `session.py` (`DS_WORKTREES` env override keeping `.claude/worktrees` default for Claude compatibility, LF writes in `set_in_progress`/`save`, `VENV` output, neutral messages, WSL Linux guard on mutating commands) and `okf_tasks.py`/`claimed()`; added `.worktrees/` to `.gitignore`; updated OKF workflow docs (`index.md`, `task-workflow.md`, `working-rules.md`, `resume.md`, `ideas/inbox.md`, `session-finish-half-removed.md`). Verified with throwaway `start` → `finish`, `DS_WORKTREES` `start --new` → `drop`, WSL `python3` tests, and `okf_tasks.py --check`.

## Context
- [Task workflow](/project/task-workflow.md) "Parallel sessions (worktrees)" and [Working rules](/project/working-rules.md).
- [Shared session notes](/project/resume.md), [.okf/index.md](/index.md), and [Ideas inbox](/ideas/inbox.md).
- `tools/session.py`, `tools/paths.py`, `.gitignore`, `CLAUDE.md`, and `GEMINI.md` (currently untracked in main).
- Related open task: [session.py finish/drop: survive a half-removed worktree](/tasks/session-finish-half-removed.md) (overlapping `touches`: `tools/session.py`, `CLAUDE.md`, `.okf/project/task-workflow.md`).

## Approach
1. **Single source of truth for agent instructions:** move shared project rules, ownership, session loop, resuming, and reporting rules into a harness-neutral file (e.g. `AGENTS.md` or `.okf/project/session-loop.md`), keeping `CLAUDE.md` and `GEMINI.md` as thin harness-specific shims (or symlinks/wrappers) that only note harness-specific mechanics (e.g. Claude's persistent worktree cwd vs. Antigravity's stateless per-command shell). Commit `GEMINI.md` (if the user wants it tracked) and update links in `.okf/index.md`, `resume.md`, `task-workflow.md`, and `session-finish-half-removed.md` so they no longer point only to `CLAUDE.md`.
2. **Harness-neutral worktree path and messages in `tools/session.py` / `tools/paths.py`:**
   - Replace Claude-only tool references (`EnterWorktree`, `ExitWorktree keep`, `TaskStop`) in `tools/session.py` docstrings/errors and `task-workflow.md` with generic instructions ("leave the worktree / stop any background process holding the worktree as its working directory before running `finish` or `drop`").
   - Decide whether to move `WT_ROOT` from `.claude/worktrees` to a neutral location like `.worktrees` (and update `.gitignore`, `paths.py` docstring, and relative venv path docs) or keep `.claude/worktrees` with an optional env override (`DS_WORKTREES`) for interoperability with Claude Code's built-in worktree tooling. Any migration must wait until no worktree is actively claimed.
   - Make `tools/session.py` help guard stateless-shell harnesses against accidentally editing/running in `main` (e.g. clear `WORKTREE` output, absolute venv path suggestion rather than depth-dependent `../../../.venv/...`, and `newline='\n'` in `set_in_progress` to avoid CRLF whole-file diffs).
3. **Shell and tool-name neutrality in OKF docs:**
   - Update `working-rules.md` and `resume.md` so editing rules apply across harnesses (use file-editing tools rather than shell redirection/heredocs regardless of Git Bash vs. PowerShell/cmd; avoid assuming Unix-only CLI utilities on Windows when native Windows or `git` equivalents exist).
   - Replace "Claude" with "the agent" / "sessions" in `ideas/inbox.md`, `task-workflow.md`, and `resume.md` where it describes ongoing workflow rather than historical notes.

## Done when
- No active workflow doc (`AGENTS.md`/`CLAUDE.md`/`GEMINI.md`, `task-workflow.md`, `working-rules.md`, `resume.md`, `ideas/inbox.md`) or `tools/session.py` requires a Claude-only tool (`EnterWorktree`, `ExitWorktree`, `TaskStop`) or assumes Git Bash.
- A simulated `session.py start` -> edit/commit in worktree -> `session.py finish` (and `drop`) works cleanly using only standard git/Python commands from a stateless shell, while still supporting Claude Code sessions sharing `.git/dsport-claims.json`.
- `.venv/Scripts/python.exe tools/okf_tasks.py --check` passes.

## Depends on
- Nothing.
