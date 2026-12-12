---
type: task
title: 'Upstream PR worktrees: build in one shared, incremental GemRB build folder'
description: 'Have gemrb_build.py build upstream PR worktrees in one shared build folder instead of a fresh folder per PR, so a PR touching a few files recompiles only those.'
status: draft
task_state: rejected
parent: gemrb-live-mcp
priority: 6
size: M
depends_on: [/tasks/build-time-usage-survey.md]
touches: [tools/gemrb_build.py, .okf/reference/gemrb-source-build.md]
tags: [build, performance, upstream]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T07:45:00Z
---

# Upstream PR worktrees: build in one shared, incremental GemRB build folder

## Why
Each upstream PR gets a new worktree `gemrb-wt\<name>` and build folder `gemrb-build\<name>`, so it starts with a
full build (configure 18 s + build 125 s). Most PRs touch a few files. Do this only if
[build-time-usage-survey](/tasks/build-time-usage-survey.md) shows that these builds add up.

## Do
- Options to compare: one build folder whose CMake source is switched between PR worktrees (a reconfigure per switch:
  check what it rebuilds), or one long-lived worktree whose branch is switched (MSBuild judges by timestamps: a
  checkout touches every file that differs between the branches).
- Keep the per-PR install folder (`<name>-install`) and the `SOURCE.txt` stamp, so a test still names what it ran.
- Measure: a PR switch plus build, against today's fresh full build.

## Done when
A second PR builds in a fraction of a full build (numbers in this file), and the recipe is in `gemrb-source-build.md`.

## Rejected (build-time-usage-survey, 2026-12-12)
All GemRB builds (full and incremental, every folder) took ~1.8 h a week against ~78 h of game builds; see the table in [build-time-usage-survey](/tasks/build-time-usage-survey.md). Speed up Stage A first ([stage-a-last-good-seed](/tasks/stage-a-last-good-seed.md)).
