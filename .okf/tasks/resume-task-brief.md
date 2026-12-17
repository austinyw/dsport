---
type: task
title: 'session.py start prints the TASK brief when it resumes a claim'
description: 'resume() prints READ FIRST but no TASK block, so resumed workers read their own task file whole (the largest own whole reads after task-file-read-share).'
status: draft
task_state: done
priority: 6
size: S
parent: task-file-read-check
touches: [tools/session.py, .okf/project/task-workflow.md]
verify_none: process tool only (session.py resume output); checked by calling resume() with save stubbed and by session.py --selftest
tags: [process, tokens]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# session.py start prints the TASK brief when it resumes a claim

**Opened (agent, 2026-12-12):** from [task-file-read-check](/tasks/task-file-read-check.md).

## Why
In the 79 runs after task-file-read-share, the three largest whole reads of a worker's own task file were all in resumed sessions (1557 tok x 123 later calls, 1504 x 49, 1215 x 10). Together they are about 0.28 M of the 0.60 M own/first/whole tokens carried. `resume()` (tools/session.py:914) prints `RESUME`, `WORKTREE`, `VENV`, the build need and READ FIRST, but it does not call `print_task_brief`, which the claim path calls (tools/session.py:404).

## Do
- Call `print_task_brief(wt, slug)` in `resume()` after `print_read_first(slug)`, where `wt = paths.local_path(claims[slug]['worktree'])`. Read the brief from the worktree's copy, since it may hold the earlier session's progress.
- Check it with a parked or orphaned test claim (or `--dry-run`, if that path prints it), and run `claude_guard.py --selftest` only if the guard changes.

## Done when
A resumed `session.py start` prints the TASK block, and the guard and session tests still pass.

## Result
**Result (claude, 2026-12-12):** `resume()` (tools/session.py) now calls `print_task_brief` on the worktree's copy of the task file after READ FIRST. Check: calling `session.resume()` on this claim with `save` stubbed printed RESUME, WORKTREE, VENV, BUILD, BASELINE, READ FIRST and then the `TASK .okf/tasks/resume-task-brief.md (~398 tok whole ...)` block; `session.py --selftest` passes (exit 0). Guard unchanged, so no guard selftest.
