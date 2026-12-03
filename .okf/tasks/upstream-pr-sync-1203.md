---
type: task
title: 'Sync the board with GitHub: six upstream PRs as of 2026-12-03'
description: 'Check the tasks and the GemRB reference against the real state of PRs #2588, #2589, #2592, #2594, #2596 and #2598, and file tasks for what changed.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: []
touches: [.okf/reference/gemrb-reference.md, .okf/reference/gemrb-upstream-mrs.md, .okf/tasks/upstream-fullscreen-window-position-submit.md]
tags: [gemrb, upstream]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T20:40:00Z
---

# Sync the board with GitHub: six upstream PRs as of 2026-12-03

## Result
- Merged 2026-12-03, issues closed: #2588 (buffered BCS read), #2589 (music channels), #2592 (OpenAL reverb error), #2598 (window size). Their work and `-submit` tasks were already `done`; [GemRB reference](/reference/gemrb-reference.md) said only "opened" and now records the merges.
- #2598 went in with only the size commit. The window-position commit (`5e74316a8`) was never pushed, so [upstream-fullscreen-window-position-submit](/tasks/upstream-fullscreen-window-position-submit.md) (which said "add it to #2598") now waits on the new work task [upstream-fullscreen-window-position-pr](/tasks/upstream-fullscreen-window-position-pr.md): a branch from master and its own issue and PR.
- Open: #2594 (config.h order) and #2596 (fullscreen cursor). Round 1 of review was answered and pushed in an interactive session (heads `3fe28db50`, `b98d1add4`). New comments since: lynx asks to drop the `dlfcn.h` check from `config.cmake` on #2594, and for the mouse position as a `Point` on #2596 (where touch input needs no change, per lynx). #2596 also conflicts with master since #2598 was merged. Filed: [upstream-efx-configure-order-review2](/tasks/upstream-efx-configure-order-review2.md) + `-submit`, [upstream-fullscreen-cursor-review2](/tasks/upstream-fullscreen-cursor-review2.md) (with the rebase) + `-submit`.
- Found on the way, unrelated to these PRs, each its own issue: [upstream-cmake-apple-project](/tasks/upstream-cmake-apple-project.md) (the standalone Apple CMake project fails at configure since 2025-08) and [upstream-cmake-object-cast-check](/tasks/upstream-cmake-object-cast-check.md) (a config check that never compiles).

## Lessons
- `gh pr view --comments` fails on this repo (GitHub's Projects (classic) GraphQL deprecation error) and prints nothing, so top-level PR comments were missed once. Use the REST API: `gh api repos/gemrb/gemrb/issues/<n>/comments` (conversation) and `.../pulls/<n>/comments` (inline). Recorded in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md).
