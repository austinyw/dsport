---
type: task
title: 'Push and open the PR: Upstream: Win32 opendir leaks its DIR on a too-long path'
description: 'The user pushes pr-win32-opendir-long-path-leak and opens the issue and PR prepared by upstream-win32-opendir-long-path-leak; a short session records the links.'
status: draft
task_state: rejected
rejected_reason: 'Not related to the port and not critical (user, 2026-12-06; user-answers-2026-12-06c)'
parent: upstream-win32-opendir-long-path-leak
priority: 9
size: XS
depends_on: [/tasks/upstream-win32-opendir-long-path-leak.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# Push and open the PR: Upstream: Win32 opendir leaks its DIR on a too-long path

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-win32-opendir-long-path-leak](/tasks/upstream-win32-opendir-long-path-leak.md) prepares the commit and texts.

## Goal
The PR for `pr-win32-opendir-long-path-leak` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Rebase `pr-win32-opendir-long-path-leak` onto current `upstream/master`, push it to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-win32-opendir-long-path-leak.md`, then the PR from `pr-win32-opendir-long-path-leak.md` with `Fixes #<issue>`.
2. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.
