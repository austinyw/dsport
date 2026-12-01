# dsport: Antigravity notes

Read `AGENTS.md` first for project ownership, workflow, session loop, resuming, and reporting rules (Antigravity loads `AGENTS.md` alongside this file).

## Antigravity (WSL under Windows)
- Antigravity always runs in WSL under Windows (`/mnt/d/Downloads/gemrb/dsport`), with stateless per-command bash shells (working directory changes do not persist across commands).
- **Worktree paths**: `session.py` prints Windows paths (`D:\...`, matching `.git/worktrees` and `dsport-claims.json`). Pass explicit `/mnt/d/...` paths to file tools, and use `git.exe -C <worktree>` (not Linux `git`) for read-only/index git operations inside a worktree because worktree `.git` files point to Windows `D:/...` paths. For signed commits inside a worktree, use WSL `git --git-dir=/mnt/d/Downloads/gemrb/dsport/.git/worktrees/<slug> --work-tree=/mnt/d/Downloads/gemrb/dsport/.claude/worktrees/<slug> commit ...` (with `BypassSandbox: true` and `< /dev/null`) so WSL's SSH signing wrapper is used. `session.py finish` automatically delegates main-checkout merges and board commits to `wsl.exe git` when launched from WSL. Linux `git` in the main checkout works for read-only inspection (`git log`, `git status`).
- **Windows `.exe` interop**: run `.venv/Scripts/python.exe` (builds, harness, `session.py start|finish|drop`) and `git.exe` (inside worktrees) directly via WSL interop:
  - Always redirect stdin with `< /dev/null` (WSL2 interop hangs Windows `.exe` processes on the Linux PTY stdin otherwise) and pass `-u` to `python.exe` for unbuffered output.
  - The standard sandbox blocks `/run/WSL/`, so run only the Windows `.exe` command itself with `BypassSandbox: true`; keep file reads, diffs, and stdlib Linux `python3` inspection (`okf_tasks.py`, `session.py status`, `dlint.py`) inside the sandbox.
  - Never run `session.py start|finish|drop` with Linux `python3`: it would invoke Linux `git` and write `/mnt/d/...` paths into `.git/worktrees` and `dsport-claims.json`, breaking Windows tools and Claude Code.
- **Harness**: `session.py start` treats a Windows Python launched from WSL (or `ANTIGRAVITY_AGENT` in the environment) as Antigravity and skips `claude-only` tasks; pass `--agent gemini` if detection ever fails (`start --dry-run --agent gemini` shows the pick). Tag a task `gemini-only` when only Antigravity may take it.
- **Leaving a worktree**: before running `session.py finish <slug>` or `drop <slug>`, ensure no background task is still running with the worktree as its working directory.
