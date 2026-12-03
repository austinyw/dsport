---
type: task
title: 'Push the window-position fix and open its own issue and PR'
description: 'The user pushes pr-upstream-fullscreen-window-position (prepared by upstream-fullscreen-window-position-pr) and opens the new issue and PR; a short session records them. #2598 was merged without this fix.'
status: draft
task_state: done
priority: 4
size: XS
depends_on: [/tasks/upstream-fullscreen-window-position.md, /tasks/upstream-fullscreen-window-position-pr.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, display, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
---

# Push the window-position fix and open its own issue and PR

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what") for [upstream-fullscreen-window-position-pr](/tasks/upstream-fullscreen-window-position-pr.md).

**Changed 2026-12-03 (upstream-pr-sync-1203):** this task first meant to add the commit to PR [#2598](https://github.com/gemrb/gemrb/pull/2598). #2598 was merged the same day with only the window-size commit, so the fix needs a new branch from master and its own issue and PR, prepared by the work task above. Wait for it.

## Goal
The window-position fix is on github.com/gemrb/gemrb in its own PR. The links are recorded.

## Steps
1. Push `pr-upstream-fullscreen-window-position` (head `ffca9c81f`, one signed commit) to `origin` (austinyw/gemrb): `git -C 'D:\Downloads\gemrb\gemrb' push -u origin pr-upstream-fullscreen-window-position`. Done 2026-12-03 (`origin` head `ffca9c81f`); the issue and PR are not opened yet.
2. Open the issue from `D:\Downloads\gemrb\pr-text\issue-fullscreen-window-position.md`, then the PR from `pr-fullscreen-window-position.md` with `Fixes #<issue>`.
3. A short session checks the pushed commits against the drafts, records the links in [GemRB reference](/reference/gemrb-reference.md), and sets this task `done`.

## Outcome: not submitted (user decision, 2026-12-03)
The user decided not to open the issue and PR: the drift happens only with a window skinner (WindowBlinds on this PC), so maintainers cannot reproduce it on a stock system ("3a" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md)), and it does not matter for the port. Our tests do not need it: the harness reads the client area afresh (`ClientToScreen` in `tools/harness.py`) before each click and screenshot, and `fullscreen_toggle` passes with the drift. The branch stays on the fork (`origin/pr-upstream-fullscreen-window-position`, `ffca9c81f`) and in `D:\Downloads\gemrb\gemrb-wt\pr-upstream-fullscreen-window-position`; the drafts stay in `D:\Downloads\gemrb\pr-text\`. Reopen only if someone reports the drift on a stock setup.
