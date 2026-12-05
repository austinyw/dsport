---
type: task
title: 'Live-game tests on Windows: push the branch, open the GemRB issue and PR'
description: 'User pushes pr-live-tests-windows to their gemrb fork and opens the issue, then the PR, from the drafts in pr-text; a short session checks them, watches AppVeyor/macOS CI and records the links.'
status: draft
task_state: open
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
- Branch `pr-live-tests-windows` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-live-tests-windows`). Commit `f22dbac1e` (rebased 2026-12-05 on upstream/master `e4bb74900`; real before/after `ctest` runs in the work task's "Verified for real"). Drafts: `D:\Downloads\gemrb\pr-text\issue-live-tests-windows.md` and `pr-live-tests-windows.md` (fill `#<issue>`; the `#<makedirectories issue>` reference only if that issue is open).
- Work task done 2026-12-03, verified for real 2026-12-05. Watch in CI: whether AppVeyor's `ctest -C Release` starts Test_gemrb_core at all (it does locally on a stock shell) ([upstream-ctest-multiconfig](/tasks/upstream-ctest-multiconfig.md)), finds the plugins' DLL deps, and whether the AppVeyor VM and the macOS runner can open the SDL window. If [upstream-getpc-onlyalive](/tasks/upstream-getpc-onlyalive.md)'s Test_Game.cpp merges first, drop its guard in this PR too.
- Check the author e-mail before the push, as in [upstream-getpc-onlyalive-submit](/tasks/upstream-getpc-onlyalive-submit.md).

## User steps
1. Push: `git -C D:\Downloads\gemrb\gemrb-wt\pr-live-tests-windows push origin pr-live-tests-windows`.
2. Open the issue, then the PR, from the drafts.
3. Tell Claude the links. Claude records them and reads the CI results. If AppVeyor or macOS fails in the live suites, file a follow-up with the log.

Reopened (user, 2026-12-05): waits for [upstream-live-tests-windows](/tasks/upstream-live-tests-windows.md) to be verified for real again before the push.
