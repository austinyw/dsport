---
type: task
title: 'Upstream issue: platforms/apple CMake project fails at configure'
description: 'platforms/apple/CMakeLists.txt includes only config.cmake, which calls IS_ATTRIBUTE_SUPPORTED from Helpers.cmake since 6f2d51b27 (2025-08), so configuring it stops with Unknown CMake command. Report it upstream (issue first; a fix only if the maintainers want one).'
status: draft
task_state: done
priority: 8
size: S
depends_on: []
touches: []
tags: [gemrb, upstream, build, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T20:40:00Z
---

# Upstream issue: platforms/apple CMake project fails at configure

## Context
- Found while answering review on #2594 ([upstream-efx-configure-order-review2](/tasks/upstream-efx-configure-order-review2.md)). Unrelated to that PR, so its own issue ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md): unrelated bugs get their own issues).
- `cmake -S platforms/apple -B <dir>` (WSL Ubuntu, CMake 4.2, on master + #2594): `config.cmake:42 (IS_ATTRIBUTE_SUPPORTED): Unknown CMake command "IS_ATTRIBUTE_SUPPORTED"`. The function lives in `cmake/Helpers.cmake`, which the Apple project never includes; the call came with `6f2d51b27` "check for c++ attributes along the rest of the feature checks" (2025-08-15).
- Unknown: whether anyone still uses this project (it only exists to produce `config.h` for an Xcode project). Ask in the issue before writing a fix.

## Steps
1. Confirm on plain `upstream/master` (same command), note the exact output.
2. Draft the issue in `D:\Downloads\gemrb\pr-text\issue-cmake-apple-project.md` (bug template; ask whether the project is still wanted), and a `-submit` task for the user to open it.

## Outcome: dropped (2026-12-03)
Not a bug: lynx on #2594 (21:58Z) said configuring `platforms/apple` on its own "is not a supported way to build it. The cmake files under platform are just extra modules." The Xcode project's `cmake "$SRCROOT"` Run Script phase is a leftover, not a build path. No issue is filed. Lesson in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) (check that a build path is supported before citing it).
