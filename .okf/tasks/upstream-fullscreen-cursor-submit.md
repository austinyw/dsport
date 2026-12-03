---
type: task
title: 'Push and open the PR: fullscreen cursor fix'
description: 'The user checks the fix in-game, pushes pr-upstream-fullscreen-cursor and opens the issue and PR prepared by upstream-fullscreen-cursor; a short session records the links.'
status: draft
task_state: needs-user
priority: 3
size: XS
depends_on: [/tasks/upstream-fullscreen-cursor.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, display, input, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Push and open the PR: fullscreen cursor fix

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"; reshaped 2026-12-02). The owed `/code-review medium`, the `mouseWarpPending` decision, the rebase and the backport moved back into [upstream-fullscreen-cursor](/tasks/upstream-fullscreen-cursor.md), now open.

## Goal
The PR for `pr-upstream-fullscreen-cursor` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Before pushing: check both directions in-game on your monitor, also starting from a black bar (the pointer should land in the centre). Use `D:\Downloads\gemrb\gemrb-build\test-upstream-fullscreen-cursor-ds1.cfg` (Dark Sun, 0.9.5 backport) or `pr-upstream-fullscreen-cursor-demo.cfg` (demo, master). This also covers the `--fg` centre-case probe, which moves the real mouse.
2. Push `pr-upstream-fullscreen-cursor` to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-fullscreen-cursor.md`, then the PR from `pr-fullscreen-cursor.md` with `Fixes #<issue>`.
3. A short session checks both against the drafts and the pushed commits, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`. Remove the `test-` worktree and its build unless [ship-own-gemrb-build](/tasks/ship-own-gemrb-build.md) takes the patch.
