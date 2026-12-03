---
type: task
title: 'Live-game tests on Windows: push the branch, open the GemRB issue and PR'
description: 'User pushes pr-live-tests-windows to their gemrb fork and opens the issue, then the PR, from the drafts in pr-text; a short session checks them, watches AppVeyor/macOS CI and records the links.'
status: draft
task_state: needs-user
priority: 4
size: XS
depends_on: [/tasks/upstream-live-tests-windows.md]
touches: [.okf/reference/gemrb-reference.md, .okf/tasks/upstream-live-tests-windows-submit.md]
tags: [gemrb, upstream, tests, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T21:00:00Z
---

# Live-game tests on Windows: push the branch, open the GemRB issue and PR

## Goal
The change from [upstream-live-tests-windows](/tasks/upstream-live-tests-windows.md) is an open issue and PR on github.com/gemrb/gemrb, and its AppVeyor and macOS CI results are recorded.

## Context
- Branch `pr-live-tests-windows` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-live-tests-windows`). Drafts are in `D:\Downloads\gemrb\pr-text` (the work task fills in the exact names).
- Not ready until the work task is done; this task waits on it.
- Check the author e-mail before the push, as in [upstream-getpc-onlyalive-submit](/tasks/upstream-getpc-onlyalive-submit.md).

## User steps
1. Push: `git -C D:\Downloads\gemrb\gemrb-wt\pr-live-tests-windows push origin pr-live-tests-windows`.
2. Open the issue, then the PR, from the drafts.
3. Tell Claude the links. Claude records them and reads the CI results. If AppVeyor or macOS fails in the live suites, file a follow-up with the log.
