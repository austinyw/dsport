---
type: task
title: 'Fullscreen window size fix: carry out the user''s choice'
description: 'After the user answers upstream-fullscreen-window-size (no PR, PR anyway, or own build only): final review and hand-over of branch pr-upstream-fullscreen-window-size, or clean-up of its worktrees and builds.'
status: draft
task_state: needs-user
priority: 4
size: S
depends_on: [/tasks/upstream-fullscreen-window-size.md]
touches: [gemrb-wt/pr-upstream-fullscreen-window-size, .okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, display, claude-only]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-01T22:10:00Z
---

# Fullscreen window size fix: carry out the user's choice

## Goal
The answer to [upstream-fullscreen-window-size](/tasks/upstream-fullscreen-window-size.md) is carried out and nothing is left half-way.

## Context
- The shrink comes from WindowBlinds on the user's PC (real window frame larger than `AdjustWindowRectEx` reports); the fix is commit `cb261da6d` on `pr-upstream-fullscreen-window-size`, the 0.9.5 backport is `test-fullscreen-window-size`. All numbers and the PR text draft are in that task.
- Check a GemRB build with `tools/gemrb_fullscreen_probe.py <install dir>` (demo game, real Ctrl+F): [Building GemRB from source](/reference/gemrb-source-build.md).

## Approach
- **(a) no PR:** remove the worktrees `gemrb-wt\pr-upstream-fullscreen-window-size` and `gemrb-wt\test-fullscreen-window-size`, their branches and their `gemrb-build` folders; note the WindowBlinds exclusion in [GemRB reference](/reference/gemrb-reference.md).
- **(b) PR (the user's choice, 2026-12-02):** rebase on current `upstream/master`, rebuild, rerun the probe cases, run `/code-review medium` on the branch ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Perfect commits"), update the commit message if the user saw the shrink without WindowBlinds, then set `needs-user` with the final PR text: the user pushes and opens the PR. Record the link in GemRB reference.
- **(c) own build only:** add the backport to the list of patches of [ship-own-gemrb-build](/tasks/ship-own-gemrb-build.md), then clean up the `pr-` worktree as in (a).

## Done when
The chosen route is finished: either the worktrees and builds are gone, or the PR link is recorded, or the patch is listed for our own build.

## Waiting on the user (2026-12-02)
The user set every upstream MR task to needs-user: they take these up themselves. Workers leave it alone; reopen only when the user says so.
