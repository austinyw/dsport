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
- **Enforced by hooks** (2026-12-01): `.claude/settings.json` runs `tools/hooks/claude_guard.py` on every Bash/PowerShell call. It blocks `cd` / `Set-Location` / `pushd` / `chdir` and any `--no-gpg-sign` / `commit.gpgsign=false`, and after `session.py start` it tells you to call `EnterWorktree`. A blocked call means: rewrite it, don't work around the hook. Changed the guard? Run `claude_guard.py --selftest`.
- **Commit signing** (verified 2026-12-01): commits are SSH-signed through the user's global `~/.gitconfig` (`commit.gpgsign`, `gpg.format ssh`, `gpg.ssh.program` = `C:/Program Files/OpenSSH/ssh-keygen.exe`, key held by the Windows `ssh-agent` service). Both PowerShell's `git.exe` and Git Bash's `git` read it, in the main checkout and in worktrees, and `session.py finish` (plain `git` on Windows) signs its merge and board commits too. Never pass `--no-gpg-sign` or `-c commit.gpgsign=false`. Git Bash's own `ssh-add -l` cannot see the Windows agent; that is harmless, since signing goes through the Windows `ssh-keygen.exe`. If a commit fails to sign, check `Get-Service ssh-agent` is running and that `C:/Windows/System32/OpenSSH/ssh-add.exe -l` lists the key; ask the user, never commit unsigned. Check with `git log --show-signature -n 3` (`%G?` = `G`).
- **Model** (user instruction, 2026-12-02): use Opus, never switch to Fable (it costs about twice as much and used up the 5-hour limit). Don't suggest `/model` Fable, and `tools/workers.py` stays pinned to `opus`.
- **Code review level** (user instruction, 2026-12-02): `/code-review medium` at most, with the level and target always typed; never `high`, `xhigh` or `max` (see "Perfect commits" in `.okf/reference/gemrb-upstream-mrs.md`).
- **Short sessions**: use `/clear` after a few tasks to start fresh.
- **Unattended workers**: `tools/workers.py -n N` runs `claude -p --permission-mode auto` per task in a loop (one fresh context per task). See "Unattended workers" in `.okf/project/task-workflow.md`.
