---
type: task
title: 'Push and open the PR: Upstream PR: BIKPlayer is never built with MSVC'
description: 'The user pushes pr-bik-msvc-ldexpf and opens the issue and PR prepared by upstream-bik-msvc-ldexpf; a short session records the links.'
status: draft
task_state: proposed
parent: upstream-bik-msvc-ldexpf
priority: 3
size: XS
depends_on: [/tasks/upstream-bik-msvc-ldexpf.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Push and open the PR: Upstream PR: BIKPlayer is never built with MSVC

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-bik-msvc-ldexpf](/tasks/upstream-bik-msvc-ldexpf.md) prepares the commit and texts.

## Goal
The PR for `pr-bik-msvc-ldexpf` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Check the work task's evidence against "Everything verified for real" (stock MSVC configure before/after, upstream AppVeyor log, Bink movie played before/after) and rebase onto current upstream/master if it moved (`tools/upstream_check.py lint` flags a stale base).
2. The user pushes `pr-bik-msvc-ldexpf` to `origin` (austinyw/gemrb), opens the issue from `D:\Downloads\gemrb\pr-text\issue-bik-msvc-ldexpf.md`, then the PR from `pr-bik-msvc-ldexpf.md` with `Fixes #<issue>`, then edits the issue's last line to the PR number.
3. A short session checks both against the drafts and the pushed commit, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.
