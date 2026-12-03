---
type: task
title: 'Check whether upstream can enable the live-game tests on Windows'
description: 'Upstream compiles Test_Map/Test_Movement/Test_Game/Test_SaveGame out on Windows and macOS (FIXME: non-linux bots fail); USE_OPENGL_BACKEND never reaches Test_gemrb_core, so even OpenGL builds skip them. Find why the bots failed and whether a guard/CMake change is worth an upstream PR.'
status: draft
task_state: open
priority: 3
size: S
depends_on: []
touches: []
tags: [gemrb, tests, upstream]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T18:00:00Z
---

# Check whether upstream can enable the live-game tests on Windows

**Opened (agent, 2026-12-03):** found in [gemrb-live-tests-msvc](/tasks/gemrb-live-tests-msvc.md).

## Goal
Know whether the `// FIXME: remove once fixed, this is excluding non-linux build bots` guard in `gemrb/tests/core/Test_Map.cpp` (and `Test_Movement.cpp`, `Test_SaveGame.cpp`, `Test_Game.cpp` on `pr-upstream-getpc-onlyalive`) can go, and if so open an upstream PR.

## Context
- The guard is `#if defined(USE_OPENGL_BACKEND) || (!defined(__APPLE__) && !defined(WIN32))`, but `USE_OPENGL_BACKEND` is only `target_compile_definitions(SDLVideo PRIVATE ...)` (`gemrb/plugins/SDLVideo/CMakeLists.txt`), so the first half is never true in `Test_gemrb_core`: that alone looks like an upstream bug.
- Locally (MSVC, VS multi-config, OpenGL backend) all the suites pass once the define reaches the test target and `tester.cfg`'s `PluginsPath` points at `plugins/<Config>` (see "Live-game suites" in [GemRB source build](/reference/gemrb-source-build.md)). The second part is a multi-config problem, like [upstream-ctest-multiconfig](/tasks/upstream-ctest-multiconfig.md).
- Unknown: why the Windows/macOS bots failed (which backend they build, whether `tester.cfg`'s `PluginsPath` was the cause). Check the commit that added the FIXME (`git log -S"excluding non-linux build bots"`) and the CI config (`.github/workflows`).

## Approach
Read the history and CI config first; only propose a change if the cause is clear (for example: make the define visible to `Test_gemrb_core` and fix `PluginsPath` for multi-config generators). Follow the upstream PR workflow (open work task + `-submit` needs-user task).

## Done when
The cause is written down here, and either an upstream PR task is filed or the reason not to is recorded.
