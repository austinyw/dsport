---
type: task
title: 'Check whether upstream can enable the live-game tests on Windows'
description: 'Upstream compiles Test_Map/Test_Movement/Test_Game/Test_SaveGame out on Windows and macOS (FIXME: non-linux bots fail); USE_OPENGL_BACKEND never reaches Test_gemrb_core, so even OpenGL builds skip them. Find why the bots failed and whether a guard/CMake change is worth an upstream PR.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [.okf/tasks/upstream-live-tests-windows-guard.md]
tags: [gemrb, tests, upstream]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T18:00:00Z
---

# Check whether upstream can enable the live-game tests on Windows

**Opened (agent, 2026-12-03):** found in [gemrb-live-tests-msvc](/tasks/gemrb-live-tests-msvc.md).

## Goal
Know whether the `// FIXME: remove once fixed, this is excluding non-linux build bots` guard in `gemrb/tests/core/Test_Map.cpp` (and `Test_Movement.cpp`, `Test_SaveGame.cpp`, `Test_Game.cpp` on `pr-upstream-getpc-onlyalive`) can go, and if so open an upstream PR.

**Result (2026-12-03):** the guard is stale. Its cause, relative `tester.cfg` paths, was fixed in `cca8e7112`. What remains is the dead `USE_OPENGL_BACKEND` check and a multi-config `PluginsPath`. Upstream PR filed as [upstream-live-tests-windows](/tasks/upstream-live-tests-windows.md).

## Context
- The guard is `#if defined(USE_OPENGL_BACKEND) || (!defined(__APPLE__) && !defined(WIN32))`, but `USE_OPENGL_BACKEND` is only `target_compile_definitions(SDLVideo PRIVATE ...)` (`gemrb/plugins/SDLVideo/CMakeLists.txt`), so the first half is never true in `Test_gemrb_core`: that alone looks like an upstream bug.
- Locally (MSVC, VS multi-config, OpenGL backend) all the suites pass once the define reaches the test target and `tester.cfg`'s `PluginsPath` points at `plugins/<Config>` (see "Live-game suites" in [GemRB source build](/reference/gemrb-source-build.md)). The second part is a multi-config problem, like [upstream-ctest-multiconfig](/tasks/upstream-ctest-multiconfig.md).
- Unknown: why the Windows/macOS bots failed (which backend they build, whether `tester.cfg`'s `PluginsPath` was the cause). Check the commit that added the FIXME (`git log -S"excluding non-linux build bots"`) and the CI config (`.github/workflows`).

## Approach
Read the history and CI config first; only propose a change if the cause is clear (for example: make the define visible to `Test_gemrb_core` and fix `PluginsPath` for multi-config generators). Follow the upstream PR workflow (open work task + `-submit` needs-user task).

## Done when
The cause is written down here, and either an upstream PR task is filed or the reason not to is recorded.

## Findings (2026-12-03)
Read from upstream history (`gemrb-wt\pr-upstream-getpc-onlyalive`, upstream/master `5d6d54150`), `.appveyor.yml`, `.github/workflows/builder.yml`, and issue gemrb/gemrb#2267. No CI run was possible from here.

- **Why the bots failed: config paths, not the engine.** `d4dcd6926` (2024-11-02) added the Map test with `-c ../../../demo/tester.cfg` and a `tester.cfg` of paths relative to the build folder (`PluginsPath = ../plugins`). That only holds for a Linux out-of-tree `build/` under the source. The same evening, `c407d7023` ("try a different path on other platforms": `demo/tester.cfg` on WIN32/APPLE) and `2074dd5ba` (`../demo/tester.cfg`, plus the guard, "disable on most bots for now, too annoying") failed to fix it. `fd09c029a` then moved the guard around the includes for macOS. AppVeyor builds in source (`-DINSOURCEBUILD=1 .`, VS 2019 generator), and macOS builds in `build/`, so neither layout matched.
- **The path problem was fixed later, but the guard stayed.** `cca8e7112` (2025-01-15, "Test_Map: remove ifdef and externalize path setting to cmake", fixes #2267, a Linux packager's out-of-source SEGFAULT) configures `tester.cfg` into `${CMAKE_BINARY_DIR}` with absolute `GamePath`/`GemRBPath` and `PluginsPath = ${CMAKE_CURRENT_BINARY_DIR}/plugins`. The test now reads `../../tester.cfg` from `$<TARGET_FILE_DIR:gemrb_core>`. It removed the path ifdef but not the bot guard, and later live suites (`LiveGameFixture.h`, Test_Movement/Test_Game/Test_SaveGame) copied the guard.
- **What still breaks on Windows today:**
  1. The `USE_OPENGL_BACKEND` half of the guard is dead in `Test_gemrb_core`. It is only `target_compile_definitions(SDLVideo PRIVATE ...)`, so even AppVeyor's tag/`buildgl` OpenGL builds compile the suites out. The guard's intent, "only where it works", doesn't hold either way: AppVeyor's own comment says GL "typically doesn't" work on the bot, and its default build is `OPENGL_BACKEND=None`.
  2. With a multi-config (VS) generator, plugins land in `gemrb/plugins/<Config>`, but `PluginsPath` has no config folder, so the suites throw "Plugin Loading Failed" (the local fix is `fix_tester_cfg` in `tools/gemrb_build.py`). On a VS build, `../../tester.cfg` from `gemrb/<Config>` does resolve to `<build>/tester.cfg`.
  3. Unknown: whether the AppVeyor VM (no GPU, `None` backend: SDL picks direct3d or software) and the GitHub macOS runner can open the SDL window the suites create. The `gemrb.exe -q` smoke run on AppVeyor must pass with `None`, which suggests it can. Only CI can answer this.
- **Verdict: worth an upstream PR.** Drop the guard everywhere, and make `PluginsPath` multi-config-aware (for example `file(GENERATE)` per config, or a per-config `tester.cfg` next to the test's working folder). The PR's own CI (AppVeyor and GitHub macOS run on PRs) is the experiment for point 3. If a bot fails, fall back to guarding only that platform with a precise reason. Filed as [upstream-live-tests-windows](/tasks/upstream-live-tests-windows.md) plus [its submit task](/tasks/upstream-live-tests-windows-submit.md). It touches the same `ADD_TEST` block as [upstream-ctest-multiconfig](/tasks/upstream-ctest-multiconfig.md), so do that one first or fold them together.