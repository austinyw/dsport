---
type: task
title: 'Push and open the PR: Upstream PR: GenerateAction matches the last action.ids entry for a string without "("'
description: 'The user pushes pr-text-action-no-paren and opens the issue and PR prepared by upstream-text-action-no-paren; a short session records the links.'
status: draft
task_state: done
priority: 5
size: XS
depends_on: [/tasks/upstream-text-action-no-paren.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T20:30:00Z
---

# Push and open the PR: GenerateAction rejects action strings without "("

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-text-action-no-paren](/tasks/upstream-text-action-no-paren.md) prepares the commit and texts.

## Goal
The PR for `pr-text-action-no-paren` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Push `pr-text-action-no-paren` (one commit on upstream/master cd2140f1a, its own branch, not stacked on `pr-text-trigger-negate-no-paren`) to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-text-action-no-paren.md`, then the PR from `pr-text-action-no-paren.md` with `Fixes #<issue>`. Body files for `gh` (title lines removed): `issue-text-action-no-paren.body.md`, `pr-text-action-no-paren.body.md`.
2. A short session checks both against the drafts and the pushed commit, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

## Result (2026-12-03)
Issue https://github.com/gemrb/gemrb/issues/2603 and PR https://github.com/gemrb/gemrb/pull/2604 opened by the user. Both bodies match the drafts (`Fixes #2603`); the PR head is `78453fa59`, the same as the local commit and the fork's branch. Actions and AppVeyor were running, SonarCloud not yet reported. Links recorded in [GemRB reference](/reference/gemrb-reference.md).
