---
type: task
title: 'Upstream PR: ctest cannot start Test_gemrb_core on MSVC when the current-directory exe search is off'
description: 'gemrb/CMakeLists.txt registers Test_gemrb_core for MSVC as `cmake -E env PATH=... Test_gemrb_core`, a bare name that only Windows'' current-directory search finds; with NoDefaultCurrentDirectoryInExePath set (as in Claude Code shells) ctest fails with "cannot find the file specified". The plugin tests already use the full path.'
status: draft
task_state: done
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

## Result (2026-12-04)
- **Cause corrected:** not the multi-config generator. CTest runs the command with WORKING_DIRECTORY = `<build>/gemrb/<Config>`, the exe's own folder, and Windows finds a bare name there through its current-directory search. Upstream AppVeyor (VS 2019, in-source, `ctest -C Release`, build-5085) passes 7/7. Claude Code shells set `NoDefaultCurrentDirectoryInExePath=1` (not in the User/Machine environment), which turns that search off. On `pr-ctest-multiconfig` reverted to master: with the variable `Test_gemrb_core` fails with "The system cannot find the file specified", without it it starts (193 passed, 2 known VFS failures).
- **Fix:** `D:\Downloads\gemrb\gemrb-wt\pr-ctest-multiconfig`, branch `pr-ctest-multiconfig`, one signed commit `4020553f6` on upstream/master `722720dd5`: `cmake: start Test_gemrb_core by its full path on MSVC` (`$<TARGET_FILE:Test_gemrb_core>`; the plugin tests in `cmake/Helpers.cmake` already use a full path). `/code-review medium`: no bugs; the commit message was reworded for its one nit; two pre-existing points in the unchanged PATH argument (it names `<build>/gemrb`, not the config folder, and bakes in the configure-time PATH) are left out of scope, harmless while the DLLs sit next to the exe. Build `gemrb-build\pr-ctest-multiconfig` (VS 2022, RelWithDebInfo, `-DUSE_TESTS=ON`): with the variable set, `ctest -C RelWithDebInfo` starts 7/7, 6 pass, `Test_gemrb_core` fails only on the known `VFSTest.MakeDirectories` / `RemoveDirectoryW` ([upstream-makedirectories-drive-root](/tasks/upstream-makedirectories-drive-root.md)).
- **Checks:** `upstream_check.py lint` 0 findings; `git diff --check` clean; CMake only (no clang-format lines); no `.okf/` in `git diff --stat upstream/master`.
- **Texts:** `D:\Downloads\gemrb\pr-text\issue-ctest-multiconfig.md`, `pr-ctest-multiconfig.md`. Since a stock Windows shell does not set the variable, maintainers reproduce it only by setting it (the issue's steps do): whether to submit at all is the user's call in [the -submit task](/tasks/upstream-ctest-multiconfig-submit.md).
