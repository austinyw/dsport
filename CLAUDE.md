# dsport: Claude Code notes

Read `AGENTS.md` first for project ownership, workflow, session loop, resuming, and reporting rules.

## Claude Code (Windows PowerShell CLI)
- Claude Code runs directly in the Windows PowerShell CLI with `.venv/Scripts/python.exe` and native Windows `git`.
- **Entering a worktree**: after `session.py start` prints `WORKTREE <path>`, call `EnterWorktree` with `path` = that printed path (do not let `EnterWorktree` create a branch itself: it branches from `origin`, and this repo has no remote).
- **Leaving a worktree**: before running `session.py finish <slug>` or `drop <slug>` in main, stop every background task started inside the worktree (`TaskStop`) and call `ExitWorktree` with `keep` (Windows cannot delete a folder held open as a shell's cwd).
- **Short sessions**: use `/clear` after a few tasks to start fresh.
