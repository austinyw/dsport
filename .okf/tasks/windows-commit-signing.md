---
type: task
title: 'Make sure Windows work correctly signs commits'
description: 'Verify and fix git commit signing for Windows-side sessions (Claude Code on PowerShell CLI and session.py finish on Windows). Claude Code only — do not take in Gemini/Antigravity (WSL).'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [CLAUDE.md, tools/session.py]
tags: [workflow, git, windows, claude-only]
generated:
  by: antigravity/gemini
  at: 2026-11-29T22:38:00Z
---

# Make sure Windows work correctly signs commits

> **Harness restriction:** Only **Claude Code** (running on Windows PowerShell) should take on this task. Do **not** claim or work this task in Gemini/Antigravity (WSL).

## Goal
Ensure commits created from Windows sessions — both task commits inside worktrees and `session.py finish` merge/board commits on `main` — are properly cryptographically signed.

## Context
- [session-wsl-git-finish](/tasks/session-wsl-git-finish.md) fixed commit signing for WSL-launched `session.py finish` by delegating to `wsl.exe git`.
- Windows-native sessions (Claude Code on PowerShell CLI) run Windows `git.exe` directly; verify its signing config (`commit.gpgsign`, `gpg.format`, `gpg.ssh.program`, signing key / agent access) in both the main checkout and git worktrees, and document any required invocation in `CLAUDE.md` or fix `tools/session.py` if needed.

## Done when
- Commits made in a Windows worktree and merge/board commits made by `session.py finish` from Windows PowerShell verify as signed (`git log --show-signature -n 3`).
- Any required setup or caveats are documented in `CLAUDE.md` (and `tools/session.py` updated if needed).

## Depends on
- None

## Outcome (2026-12-01)
Already working; no code change needed. The global `~/.gitconfig` SSH-signs every commit through the Windows OpenSSH `ssh-keygen.exe` and `ssh-agent` service. The last 300 commits on main all verify (`%G?` = `G`), including `session.py finish` merges made from Windows. `session.py` passes no signing overrides. Setup and troubleshooting are in `CLAUDE.md` ("Commit signing").
