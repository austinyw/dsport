---
type: task
title: 'session.py finish: refuse a merge while the task file still says in-progress'
description: 'finish merged seven branches whose task file still said task_state: in-progress, leaving them on the board as stalled work after the claim was gone.'
status: draft
task_state: in-progress
priority: 4
size: S
depends_on: []
touches: [tools/session.py]
tags: [tools, tasks, workflow]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-07T00:00:00Z
---

# session.py finish: refuse a merge while the task file still says in-progress

## Goal
A task cannot reach main still marked `in-progress`.

## Context
- [board-stale-in-progress](/tasks/board-stale-in-progress.md) found seven merged tasks left at `in-progress`. `start` sets the state in the worktree (`set_in_progress`), and `finish` checks the suite gate but not the task's own `task_state`.
- `finish` already reads the branch's task file for `verify:` / `verify_none:` (receipt.py) and for `needs-user` (workers' verifier), so the check fits there.
- Allowed end states at finish: `done`, `needs-user`, `rejected`, `later` (and `open`/`proposed` for a split-off?). Decide which; at least `in-progress` must be refused, naming the fix (`task_state: done` plus a Result line).

## Done when
`finish` on a branch whose task file says `in-progress` refuses with a message saying to set the state; a selftest or unit check covers it; the existing finish path still merges a `done` task.
