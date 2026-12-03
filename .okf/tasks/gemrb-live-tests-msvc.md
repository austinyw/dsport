---
type: task
title: 'Run GemRB live-game unit tests in our MSVC build'
description: 'MapTest, MovementTest and GameTest are compiled out of the local MSVC Test_gemrb_core even with OPENGL_BACKEND=OpenGL, and tester.cfg has a single-config PluginsPath; make gemrb_build.py --only test run them.'
status: draft
task_state: done
priority: 6
size: S
depends_on: []
touches: [tools/gemrb_build.py, tools/gemrb_live_tests.cmake, .okf/reference/gemrb-source-build.md]
tags: [gemrb, tests, tooling]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T16:00:00Z
---

# Run GemRB live-game unit tests in our MSVC build

**Opened (agent, 2026-12-03):** found in [upstream-getpc-onlyalive](/tasks/upstream-getpc-onlyalive.md).

## Goal
`tools/gemrb_build.py <src> <name> --only test` also runs the live-game tests (`MapTest`, `MovementTest`, `TraversabilityLiveTest`, `GameTest`), so upstream PRs that touch game state get tested here as on the Linux bots.

**Result (2026-12-03):** done: configure injects `tools/gemrb_live_tests.cmake` (adds `USE_OPENGL_BACKEND` to `Test_gemrb_core` only) and `--only test` fixes `PluginsPath` in `<build>/tester.cfg` and prints the live suites; on `pr-upstream-getpc-onlyalive` all 7 live suites run, 281 passed, only the 2 known VFS failures (`SaveGameTest` skips without game folders). Follow-up: [upstream-live-tests-windows-guard](/tasks/upstream-live-tests-windows-guard.md).

## Context
- `gemrb/tests/core/Test_Map.cpp`, `Test_Movement.cpp` (and the new `Test_Game.cpp` on `pr-upstream-getpc-onlyalive`) are wrapped in `#if defined(USE_OPENGL_BACKEND) || (!defined(__APPLE__) && !defined(WIN32))`. Our build has `OPENGL_BACKEND:STRING=OpenGL` in `CMakeCache.txt`, yet the suites are absent from `Test_gemrb_core.exe`: the `USE_OPENGL_BACKEND` define does not reach the test target (find where it is set: likely a private compile definition of the video plugin or `gemrb_core`).
- `LiveGameTest::SetUpTestSuite` reads `../../tester.cfg` relative to the working folder; the generated `<build>\tester.cfg` has `PluginsPath = <build>/gemrb/plugins`, but the VS multi-config build puts plugins in a config subfolder, so it throws "Plugin Loading Failed".
- Worked by hand (2026-12-03): guard removed, scratch `D:\Downloads\gemrb\gemrb-build\gtest-getpc\tester.cfg` with `GemRBPath`/`PluginsPath` = the install (`<name>-install`, `.../plugins`), `GamePath` = `<src>/demo`, `UseAsLibrary = 1`, `AudioDriver = none`; `Test_gemrb_core.exe --gtest_filter=GameTest.*` from `gtest-getpc\a\b` with the install and `<build>\gemrb\RelWithDebInfo` on `PATH`.

## Approach
- `gemrb_build.py --only test`: write such a cfg in a scratch folder and run `Test_gemrb_core` a second time from `<scratch>\a\b` with a filter for the live suites; or pass the define for a local-only build.
- Whether the guard should change upstream is a separate question (the FIXME says the bots fail there); do not touch it in a PR without checking why.

## Done when
`--only test` reports the live suites run (passing on unmodified master or listed as known failures).
