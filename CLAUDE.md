# dsport: Claude Code notes

Read `AGENTS.md` first for project ownership, workflow, session loop, resuming, and reporting rules.

## Claude Code (Windows PowerShell CLI)
- Claude Code runs directly in the Windows PowerShell CLI with `.venv/Scripts/python.exe` and native Windows `git`.
- **Harness**: `session.py start` sees `CLAUDECODE=1` (set in every Claude Code shell) and skips `gemini-only` tasks. Tag a task `claude-only` when only Claude Code may take it.
- **Entering a worktree**: after `session.py start` prints `WORKTREE <path>`, call `EnterWorktree` with `path` = that printed path (do not let `EnterWorktree` create a branch itself: it branches from `origin`, and this repo has no remote).
- **Leaving a worktree**: before running `session.py finish <slug>` or `drop <slug>` in main, stop every background task started inside the worktree (`TaskStop`) and call `ExitWorktree` with `keep` (Windows cannot delete a folder held open as a shell's cwd).
- **Commands in a worktree** (user instruction, 2026-12-01; most blocked commands came from a drifting cwd):
  - Never `cd` in Bash or PowerShell. The shell keeps its cwd between calls, so a relative `cd` stacks up and later relative paths break. Run every command from the worktree root and write paths from there (`tools/build_game.py`, `build/build.log`, `tests/scenarios/...`).
  - Call Python by the absolute `VENV` path that `session.py start` prints (`& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/...`), never by a `../../..` chain.
  - Use absolute paths for anything outside the worktree: the main checkout's `work/`, `extract/`, the scratchpad, and the GemRB folders.
  - Create an output folder before redirecting into it (`mkdir -p build`): a fresh worktree has no `build/`.
  - Wait for long jobs with `run_in_background` and its completion notice, never `sleep`. Edit scratchpad files with Edit/Write, not `sed -i`: the scratchpad is on another drive.
- **Short sessions**: use `/clear` after a few tasks to start fresh.
