---
type: task
title: 'Remove the OKF update log'
description: 'log.md stopped on 2026-11-24 and nothing reads it; change history lives in git and the task concepts.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [.okf/log.md, .okf/index.md]
tags: [okf, workflow]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T12:00:00Z
---

# Remove the OKF update log

## Goal
The bundle has no stale history file: `log.md` either is current or does not exist (user, 2026-11-28).

## Why removed, not caught up
- OKF v0.2 §9 makes `log.md` optional (MAY); §3 recommends git for history.
- Change history is already where agents look: one `task <slug>: ...` commit per task (`git log --oneline`), the task concepts in [/tasks/](/tasks/index.md) (state and results), each concept's `generated.at`, and [Shared session notes](/project/resume.md).
- Keeping it current would make every task append to one shared file, a merge conflict on most `session.py finish` runs with parallel sessions.

## Done when
`log.md` deleted, its link gone from the bundle index, validator passes.
