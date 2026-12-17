---
type: task
title: 'Push and open the PR: GemRB: a click on a small creature standing on its tile edge selects nobody'
description: 'The user pushes pr-isover-tile-edge and opens the issue and PR prepared by upstream-isover-tile-edge; a short session records the links.'
status: draft
task_state: needs-user
parent: upstream-isover-tile-edge
priority: 5
size: XS
depends_on: [/tasks/upstream-isover-tile-edge.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T19:00:00Z
---

# Push and open the PR: GemRB: a click on a small creature standing on its tile edge selects nobody

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-isover-tile-edge](/tasks/upstream-isover-tile-edge.md) prepared the commit and texts.

## Goal
The PR for `pr-isover-tile-edge` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Rebase `pr-isover-tile-edge` (D:\Downloads\gemrb\gemrb-wt\pr-isover-tile-edge, one commit) onto current `upstream/master`, push it to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\pr-isover-tile-edge.md` ("Issue" part), then the PR from its "PR" part with `Fixes #<issue>`, then put the PR number into the issue's last line.
2. A short session checks both against the draft and the pushed commit, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.
