---
type: task
title: 'Push and open the PR: Upstream: a resource folder with one file is skipped as empty'
description: 'The user pushes pr-single-file-dir-empty and opens the issue and PR prepared by upstream-single-file-dir-empty; a short session records the links.'
status: draft
task_state: proposed
parent: upstream-single-file-dir-empty
priority: 3
size: XS
depends_on: [/tasks/upstream-single-file-dir-empty.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Push and open the PR: Upstream: a resource folder with one file is skipped as empty

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-single-file-dir-empty](/tasks/upstream-single-file-dir-empty.md) prepares the commit and texts.

## Goal
The PR for `pr-single-file-dir-empty` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Check the work task's evidence against "Everything verified for real" (demo game, one-file `sounds` and `movies` folders, before/after logs) and rebase onto current upstream/master if it moved (`tools/upstream_check.py lint` flags a stale base).
2. The user pushes `pr-single-file-dir-empty` to `origin` (austinyw/gemrb), opens the issue from `D:\Downloads\gemrb\pr-text\issue-single-file-dir-empty.md`, then the PR from `pr-single-file-dir-empty.md` with `Fixes #<issue>`, then edits the issue's last line to the PR number.
3. A short session checks both against the drafts and the pushed commit, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.
