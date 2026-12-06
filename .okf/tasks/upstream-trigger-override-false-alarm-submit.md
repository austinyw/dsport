---
type: task
title: 'Push and open the PR: Upstream PR: false "overrides existing trigger" for identical object triggers'
description: 'The user pushes pr-trigger-override-flags and opens the issue and PR prepared by upstream-trigger-override-false-alarm; a short session records the links.'
status: draft
task_state: rejected
priority: 3
size: XS
depends_on: [/tasks/upstream-trigger-override-false-alarm.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:59:00Z
---

# Push and open the PR: Upstream PR: false "overrides existing trigger" for identical object triggers

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-trigger-override-false-alarm](/tasks/upstream-trigger-override-false-alarm.md) prepares the commit and texts.

## Goal
The PR for `pr-trigger-override-flags` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Push `pr-trigger-override-flags` to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-trigger-override-flags.md`, then the PR from `pr-trigger-override-flags.md` with `Fixes #<issue>`.
2. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

Reopened (user, 2026-12-05): waits for [upstream-trigger-override-false-alarm](/tasks/upstream-trigger-override-false-alarm.md) to be verified for real again before the push.

## Closed (user, 2026-12-06)
Rejected with [upstream-trigger-override-false-alarm](/tasks/upstream-trigger-override-false-alarm.md): nothing to push.
