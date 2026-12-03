---
type: task
title: 'Put the fullscreen fixes on the ship GemRB build'
description: 'Cherry-pick the pointer and window-size fullscreen fixes onto the ship branch and rebuild ship-install, so the normal dev build has them.'
status: draft
task_state: open
priority: 3
size: S
depends_on: [/tasks/fullscreen-toggle.md]
touches: [gemrb-wt/ship, gemrb-build/ship-install]
tags: [display, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:40:00Z
---

# Put the fullscreen fixes on the ship GemRB build

## Goal
`ship` is "the shipped commit plus our pending fixes" ([ship-own-gemrb-build](/tasks/ship-own-gemrb-build.md)), but it is still plain 0.9.5 `b33f0e727`. Add the two fullscreen fixes so main's build gets them.

## Context
- Branch `test-fullscreen-both` (worktree `D:\Downloads\gemrb\gemrb-wt\test-fullscreen-both`) already has both on 0.9.5: `b0c070ef0` (pointer, from `8d96e16b4`) and `bad1e9381` (window size, from `62fa9af33`). Fast-forward `ship` to it, or cherry-pick the two.
- The window-size backport has no `#ifdef _WIN32`, unlike the final upstream commit `7618334c1` on `pr-upstream-fullscreen-window-size`; take the upstream version's guards and comment if convenient.
- Rebuilding `ship-install` while another worker runs the harness on it fails on a locked DLL (see [upstream-fullscreen-window-size](/tasks/upstream-fullscreen-window-size.md)): build when no harness run is going, or build to a new install and switch `tools/paths.py`.
- A third commit is coming: the window-position fix ([upstream-fullscreen-window-position](/tasks/upstream-fullscreen-window-position.md), 2026-12-03), also to be added to `test-fullscreen-both`; take all three.
- Wait for the user's check in [fullscreen-toggle](/tasks/fullscreen-toggle.md) first.

## Done when
`ship-install` contains both fixes and `harness.py --all` passes on it.
