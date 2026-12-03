---
type: task
title: 'Push and open the PR: Offer a fix for Game::GetPC(slot, onlyAlive) to GemRB upstream'
description: 'The user pushes pr-upstream-getpc-onlyalive and opens the issue and PR prepared by upstream-getpc-onlyalive; a short session records the links.'
status: draft
task_state: needs-user
priority: 7
size: XS
depends_on: [/tasks/upstream-getpc-onlyalive.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T14:00:00Z
---

# Push and open the PR: Offer a fix for Game::GetPC(slot, onlyAlive) to GemRB upstream

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-getpc-onlyalive](/tasks/upstream-getpc-onlyalive.md) prepares the commit and texts.

## Goal
The PR for `pr-upstream-getpc-onlyalive` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Push `pr-upstream-getpc-onlyalive` to `origin` (austinyw/gemrb); open the issue, then the PR with `Fixes #<issue>`, from the drafts in `D:\Downloads\gemrb\pr-text`.
2. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.
