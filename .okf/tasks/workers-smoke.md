---
type: task
title: 'Workers smoke test'
description: 'A tiny task for testing tools/workers.py end to end: check the task board and record the result.'
status: draft
task_state: done
priority: 9
size: S
depends_on: [/tasks/worker-supervisor.md]
touches: [.okf/tasks/workers-smoke.md]
tags: [workflow, test]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Workers smoke test

## Goal
Prove an unattended worker ([Unattended worker supervisor](/tasks/worker-supervisor.md)) can claim, commit and finish a task. Run `.venv/Scripts/python.exe tools/okf_tasks.py --check` in the worktree, write its output as a one-line result under this Goal, set `task_state: done`, regenerate the board and commit. No scenarios needed: nothing but this file changes.

Result (2026-12-01): an unattended worker claimed the task; `okf_tasks.py --check` printed `ok`.

## Done when
This file says done with the check's result, merged into main by `session.py finish`.
