---
type: task
title: 'Claude Code hooks that enforce the worktree and signing rules'
description: 'Project hooks block cd / Set-Location and unsigned commits, and tell Claude to call EnterWorktree after session.py start prints WORKTREE.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [.claude/settings.json, tools/hooks/claude_guard.py, CLAUDE.md]
tags: [workflow, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T00:00:00Z
---

# Claude Code hooks that enforce the worktree and signing rules

## Goal
`CLAUDE.md` rules are advisory, and a session broke two of them (it ran `cd` into a worktree and never called `EnterWorktree`). Hooks run on every tool call, so they enforce the rules instead.

## Plan
- `tools/hooks/claude_guard.py pre`: a PreToolUse hook on Bash|PowerShell. It exits 2 (blocks the call) on a `cd`, `Set-Location`, `sl`, `pushd`, `Push-Location`, `popd` or `chdir` command, and on `--no-gpg-sign` or `commit.gpgsign=false`. Quoted strings and heredoc bodies are ignored, so a commit message that mentions `cd` passes.
- `tools/hooks/claude_guard.py post`: a PostToolUse hook. After `session.py start` prints `WORKTREE <path>`, it adds context telling Claude to call `EnterWorktree` with that path now.
- `--selftest` checks both against sample commands.
- Registered in the committed `.claude/settings.json`; Gemini does not read it.

## Done when
- The self-test passes, the pipe test of each hook gives the expected exit code and output, and `CLAUDE.md` says the rules are enforced by hooks.
