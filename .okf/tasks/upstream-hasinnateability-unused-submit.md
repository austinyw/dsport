---
type: task
title: 'Push and open the PR: Upstream: HasInnateAbility checks the Sender, its own function is never registered'
description: 'The user pushes pr-hasinnateability and opens the issue and PR prepared by upstream-hasinnateability-unused; a short session records the links.'
status: draft
task_state: open
priority: 3
size: XS
depends_on: [/tasks/upstream-hasinnateability-unused.md]
parent: upstream-hasinnateability-unused
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# Push and open the PR: Upstream: HasInnateAbility checks the Sender, its own function is never registered

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-hasinnateability-unused](/tasks/upstream-hasinnateability-unused.md) prepares the commit and texts.

## Goal
The PR for `pr-hasinnateability` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Push `pr-hasinnateability` to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-hasinnateability.md`, then the PR from `pr-hasinnateability.md` with `Fixes #<issue>`, then put the PR number into the issue's closing `A fix is ready: PR #<number>.` line.
2. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

Reopened (user, 2026-12-05): waits for [upstream-hasinnateability-unused](/tasks/upstream-hasinnateability-unused.md) to be verified for real again before the push.
