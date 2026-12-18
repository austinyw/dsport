---
type: task
title: 'Push and open the PR: GemRB: a click on a small creature standing on its tile edge selects nobody'
description: 'The user pushes pr-isover-tile-edge and opens the issue and PR prepared by upstream-isover-tile-edge; a short session records the links.'
status: draft
task_state: done
verify_none: GitHub submission verification only.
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
1. User runs `pwsh -File "D:\Downloads\gemrb\pr-text\submit-2026-12-18.ps1"`. Signed 583b63806 was current on master 5a9dff654 at preparation. The script checks upstream, pushes, opens and cross-links both submissions. Look in `pr-text\.submit-2026-12-18\state.json` for progress and `result.txt` for numbers.
2. A short session checks both against the draft and the pushed commit, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

Result (2026-12-18): Verified and recorded [issue #2686](https://github.com/gemrb/gemrb/issues/2686) and [PR #2687](https://github.com/gemrb/gemrb/pull/2687), both drafts, cross-links and single commit 583b63806 targeting master.
