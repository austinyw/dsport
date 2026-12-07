---
type: task
title: 'Push and open the PR: a text action parameter stops at the end of the string'
description: 'The user pushes pr-text-action-param-overrun and opens the issue and PR prepared by upstream-text-action-param-overrun; a short session records the links.'
status: draft
task_state: done
priority: 4
size: XS
depends_on: [/tasks/upstream-text-action-param-overrun.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---
# Push and open the PR: a text action parameter stops at the end of the string

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-text-action-param-overrun](/tasks/upstream-text-action-param-overrun.md) prepared the commit and the texts.

## Goal
The PR for `pr-text-action-param-overrun` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
0. Search open upstream issues/PRs for the same fix first (the unattended work session did not use `gh`).
1. Push `pr-text-action-param-overrun` (one commit on upstream/master e4bb74900 since the 2026-12-05 re-verification; the point commit moved to `pr-text-point-param-overrun`, see [upstream-text-point-param-overrun](/tasks/upstream-text-point-param-overrun.md)) to `origin` (austinyw/gemrb). Open the issue from `D:\Downloads\gemrb\pr-text\issue-text-action-param-overrun.md`, then the PR from `pr-text-action-param-overrun.md` with `Fixes #<issue>`.
2. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

Reopened (user, 2026-12-05): waits for [upstream-text-action-param-overrun](/tasks/upstream-text-action-param-overrun.md) to be verified for real again before the push.

## Submitted (2026-12-07)
Submitted by the user 2026-12-07 (`pr-text\batch-2026-12-07\submit.ps1`): issue https://github.com/gemrb/gemrb/issues/2650, PR https://github.com/gemrb/gemrb/pull/2651, open; PR head `90042dcb5` = local `pr-text-action-param-overrun`; the issue ends with `A fix is ready: PR #2651.` Recorded in [GemRB reference](/reference/gemrb-reference.md) ([upstream-pr-submit-1207](/tasks/upstream-pr-submit-1207.md)).
