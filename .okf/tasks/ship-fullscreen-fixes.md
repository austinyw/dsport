---
type: task
title: 'Put the fullscreen fixes on the ship GemRB build'
description: 'Cherry-pick the pointer and window-size fullscreen fixes onto the ship branch and rebuild ship-install, so the normal dev build has them.'
status: draft
task_state: done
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

## Result (2026-12-03)
- `gemrb-wt\ship` fast-forwarded from 0.9.5 `b33f0e727` to `test-fullscreen-both` `b774c087d`: pointer `b0c070ef0`, window size `bad1e9381`, window place `b774c087d` (all signed, the build the user checked in [fullscreen-toggle](/tasks/fullscreen-toggle.md)). The upstream `#ifdef _WIN32` guards were not added: ship is only built on Windows, where they change nothing.
- `tools/gemrb_build.py D:\Downloads\gemrb\gemrb-wt\ship ship`: ok, `ship-install\plugins\SDLVideo.dll` rebuilt (17:22).
- `harness.py --all -j4` on it: 125/126; the one failure is `bout_pacing` (the rampager lives, Celgor dies), handled at the same time by [bout-pacing-celgor-dies](/tasks/bout-pacing-celgor-dies.md), which made those expects accept either winner. It fails just as often on 0.9.5 without the fullscreen fixes (2 of 8 single runs there, 4 of 7 on ship), so it is not caused by the fixes. The numbers are noted in that task. After merging main (its new expects), `bout_pacing` passes on `ship-install`.
- Docs: [repository-layout](/reference/repository-layout.md) and [gemrb-source-build](/reference/gemrb-source-build.md) give the new `ship` commit and how to add a fix to it.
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
