---
type: task
title: 'Push and open the PR: GemRB: hiding on a dark spot always succeeds (unsigned wrap in TryToHide)'
description: 'The user pushes pr-hide-light-unsigned-wrap and opens the issue and PR prepared by upstream-hide-light-unsigned-wrap; a short session records the links.'
status: draft
task_state: done
parent: upstream-hide-light-unsigned-wrap
priority: 6
size: XS
depends_on: [/tasks/upstream-hide-light-unsigned-wrap.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T16:30:00Z
---

# Push and open the PR: GemRB: hiding on a dark spot always succeeds

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-hide-light-unsigned-wrap](/tasks/upstream-hide-light-unsigned-wrap.md) prepared the commit and texts.

## Goal
The PR for `pr-hide-light-unsigned-wrap` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Rebase `pr-hide-light-unsigned-wrap` (D:\Downloads\gemrb\gemrb-wt\pr-hide-light-unsigned-wrap, one commit) onto current `upstream/master`, push it to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\pr-hide-light-unsigned-wrap.md` ("Issue" part), then the PR from its "PR" part with `Fixes #<issue>`.
2. A short session checks both against the draft and the pushed commit, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

## Result (2026-12-12)
Rebased onto upstream/master `79e5d0085` (head `a8370210f`, lint 0 findings), submitted by the user: issue https://github.com/gemrb/gemrb/issues/2682, PR https://github.com/gemrb/gemrb/pull/2683; links recorded in [GemRB reference](/reference/gemrb-reference.md).
