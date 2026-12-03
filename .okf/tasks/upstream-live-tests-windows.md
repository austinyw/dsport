---
type: task
title: 'Upstream PR: run the live-game test suites on Windows and macOS'
description: 'Drop the stale "excluding non-linux build bots" guard from Test_Map/Test_Movement/Test_Game/Test_SaveGame (its cause, relative tester.cfg paths, was fixed in cca8e7112) and make tester.cfg PluginsPath work with multi-config (VS) generators.'
status: draft
task_state: open
priority: 4
size: S
depends_on: [/tasks/upstream-live-tests-windows-guard.md]
touches: [gemrb-wt/pr-live-tests-windows, D:/Downloads/gemrb/pr-text]
tags: [gemrb, upstream, tests, build, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T21:00:00Z
---

# Upstream PR: run the live-game test suites on Windows and macOS

## Goal
An upstream-ready branch `pr-live-tests-windows` (new `gemrb-wt` worktree on current upstream/master). It removes the `// FIXME: remove once fixed, this is excluding non-linux build bots` guard and makes the suites pass on our VS 2022 build with both `OPENGL_BACKEND=OpenGL` and `None`, without `tools/gemrb_live_tests.cmake` or `fix_tester_cfg`.

## Context
See "Findings" in [upstream-live-tests-windows-guard](/tasks/upstream-live-tests-windows-guard.md). In short:
- The guard came from `2074dd5ba` (2024-11-02), when `tester.cfg` used build-relative paths. `cca8e7112` (2025-01-15) fixed the paths with CMake, but the guard stayed and was copied into `LiveGameFixture.h` users.
- Its `defined(USE_OPENGL_BACKEND)` half never fires: the define is PRIVATE to SDLVideo.
- With a VS generator, `PluginsPath = ${CMAKE_CURRENT_BINARY_DIR}/plugins` misses the `<Config>` folder.
- The same `ADD_TEST` block is changed by [upstream-ctest-multiconfig](/tasks/upstream-ctest-multiconfig.md): rebase on it, or fold both into one PR if upstream prefers.

## Steps
1. Branch from upstream/master. Remove the guard from every test file that has it (`git grep "excluding non-linux"`).
2. Fix `PluginsPath` for multi-config generators. Ideas: `file(GENERATE OUTPUT ${CMAKE_BINARY_DIR}/gemrb/$<CONFIG>/tester.cfg ...)` with `$<TARGET_FILE_DIR:...>` for the plugins, plus a matching `-c` path, or set it from `CMAKE_CFG_INTDIR`. Keep single-config builds (Linux bot, packagers out of source, #2267) unchanged.
3. Verify locally: `tools/gemrb_build.py` with OpenGL, and once with `-DOPENGL_BACKEND=None` (AppVeyor's default; add an option to the tool if needed). Run the live suites (`--only test`) with the local shims turned off.
4. Note in the PR text that AppVeyor and the macOS runner are the real test: no local macOS. If a bot can't open a window, guard that platform alone, with the real reason.
5. Write the issue and PR drafts in `D:\Downloads\gemrb\pr-text`. Commit, run `/code-review medium <branch>`, then file `-submit` (already filed: [upstream-live-tests-windows-submit](/tasks/upstream-live-tests-windows-submit.md), update its Context).
6. Once merged upstream, drop `tools/gemrb_live_tests.cmake` and `fix_tester_cfg` from `tools/gemrb_build.py` (follow-up task).
