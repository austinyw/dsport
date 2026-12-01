---
type: task
title: 'Unattended workers for Antigravity?'
description: 'Find out whether the Gemini/Antigravity harness should get an unattended worker loop like tools/workers.py, and how it would run headless.'
status: draft
task_state: done
priority: 9
size: S
depends_on: [/tasks/worker-followups.md]
touches: [.okf/tasks/workers-smoke-blocked.md]
tags: [workflow, sessions, automation, test]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T13:00:00Z
---

# Unattended workers for Antigravity?

## Goal
[Unattended worker supervisor](/tasks/worker-supervisor.md) runs Claude Code headless. `GEMINI.md` describes a second harness (Antigravity on WSL). Should it get the same loop? That depends on whether the user runs Antigravity unattended at all and which command starts a headless, one-prompt Antigravity session on their machine: neither is in the repo. Read `GEMINI.md` and `tools/workers.py`, write down what a Gemini worker loop would need, and get the open points answered.

Result (2026-12-01): the user answered "no, just for claude": unattended workers are Claude Code only. No Gemini loop; `gemini-workers` was deleted. This also proved the needs-user path of `workers.py`: the worker wrote the questions below, set needs-user and filed the waiting work on its own.

## Done when
Either the questions are answered and the work is planned, or the questions are written down for the user.

## Questions for the user (needs-user, 2026-12-01)
1. Do you want to run Antigravity unattended at all, or only interactively? (If not, close this task and `gemini-workers`.)
2. Which command starts a headless, one-prompt Antigravity session that exits when done (the analogue of `claude -p <prompt> --permission-mode auto --output-format json`)? Does it run from WSL or from Windows, and which permission/approval mode lets it run Windows `.exe` commands with `BypassSandbox` without prompting?
3. Does it print a machine-readable result (JSON with the final message, turns, errors) that a supervisor can log, and how does it report a usage-limit stop?
4. Should Gemini and Claude workers run side by side (one supervisor with `--agent claude|gemini`), or separately?

## What a Gemini worker loop would need (from GEMINI.md and tools/workers.py)
- `workers.py` already polls `session.py start --dry-run --agent claude`; a Gemini worker would pass `--agent gemini`, so `claude-only` tasks are skipped and `gemini-only` tasks become eligible.
- The prompt must be rewritten for Antigravity: no `EnterWorktree`/`ExitWorktree`/`TaskStop`; instead explicit `/mnt/d/...` paths, `git.exe -C <worktree>` for reads, the WSL `git --git-dir=... --work-tree=... commit` form for signed commits, `< /dev/null` on every `.exe`, `python.exe -u`, and `manage_task kill` before `finish`.
- `child_env()` would have to set `ANTIGRAVITY_AGENT` (or rely on `--agent gemini` in the prompt) and drop the `CLAUDECODE` variables as now.
- Result parsing (`slug/outcome/why/filed` lines, error/back-off detection) depends on the headless command's output format (question 3).

## What I tried
Read `GEMINI.md`, `tools/workers.py` and the "Unattended workers" section of `task-workflow.md`. The repo has no headless Antigravity command, so I could not plan the work any further. The work that waited for the answers was filed as `gemini-workers` (deleted after the answer).
