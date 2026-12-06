---
type: task
title: 'Push and open the PR: Upstream PR: SDL audio backend hangs GemRB during IWD intro movies'
description: 'The user pushes pr-sdl-movie-hang and opens the issue and PR prepared by upstream-sdl-movie-hang; a short session records the links.'
status: draft
task_state: rejected
parent: upstream-sdl-movie-hang
priority: 3
size: XS
depends_on: [/tasks/upstream-sdl-movie-hang.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T23:59:00Z
---

# Push and open the PR: Upstream PR: SDL audio backend hangs GemRB during IWD intro movies

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-sdl-movie-hang](/tasks/upstream-sdl-movie-hang.md) prepares the commit and texts.

## Goal
The PR for `pr-sdl-movie-hang` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Push `pr-sdl-movie-hang` to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-sdl-movie-hang.md`, then the PR from `pr-sdl-movie-hang.md` with `Fixes #<issue>`, then put the PR number into the issue's closing line.
2. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

Reopened (user, 2026-12-05): waits for [upstream-sdl-movie-hang](/tasks/upstream-sdl-movie-hang.md) to be verified for real again before the push.

## Closed (user, 2026-12-06)
Rejected with [upstream-sdl-movie-hang](/tasks/upstream-sdl-movie-hang.md): nothing to push.
