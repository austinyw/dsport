---
type: task
title: 'Upstream PR: ctest cannot start Test_gemrb_core with a Visual Studio (multi-config) build'
description: 'gemrb/CMakeLists.txt registers Test_gemrb_core for MSVC as `cmake -E env PATH=<build>/gemrb Test_gemrb_core`, a bare name; with a VS generator the exe is in <build>/gemrb/<Config>, so ctest fails with "cannot find the file specified". The plugin tests already use the full path.'
status: draft
task_state: open
priority: 7
size: XS
depends_on: [/tasks/gemrb-ctest-local.md]
touches: [gemrb-wt/pr-ctest-multiconfig]
tags: [gemrb, upstream, build, testing, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T20:00:00Z
---

# Upstream PR: ctest cannot start Test_gemrb_core on a VS build

## Goal
`ctest -C RelWithDebInfo --test-dir <build>` starts all 7 test exes on our VS 2022 out-of-tree build.

## Context
Found by [gemrb-ctest-local](/tasks/gemrb-ctest-local.md) (2026-12-03). `gemrb/CMakeLists.txt` ~228, MSVC branch: `COMMAND ${CMAKE_COMMAND} -E env "PATH=${CMAKE_BINARY_DIR}/gemrb;$ENV{PATH}" Test_gemrb_core` with `WORKING_DIRECTORY $<TARGET_FILE_DIR:gemrb_core>`. The plugin tests (cmake/Helpers.cmake ~522) pass `$<TARGET_FILE_DIR:gemrb_core>/$<TARGET_FILE_NAME:Test_x>` instead. With a multi-config generator the exe sits in `<build>/gemrb/<Config>`, which is not on that PATH. (`$ENV{PATH}` is also baked in at configure time: the whole user PATH lands in CTestTestfile.cmake.) Until fixed, `tools/gemrb_build.py --only test` runs the exes itself.

## Steps
1. Use `$<TARGET_FILE:Test_gemrb_core>` in the MSVC branch; check upstream's CI (AppVeyor, VS 2019, in-source) does not rely on the bare name.
2. Confirm ctest starts 7/7 (the only failures being [the MakeDirectories bug](/tasks/upstream-makedirectories-drive-root.md)), prepare texts, run `/code-review medium <target>`, file the `-submit` task. Small enough to ask upstream first whether they want it.
