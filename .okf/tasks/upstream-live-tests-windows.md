---
type: task
title: 'Upstream PR: run the live-game test suites on Windows and macOS'
description: 'Drop the stale "excluding non-linux build bots" guard from Test_Map/Test_Movement/Test_Game/Test_SaveGame (its cause, relative tester.cfg paths, was fixed in cca8e7112) and make tester.cfg PluginsPath work with multi-config (VS) generators.'
status: draft
task_state: done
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

## Result (2026-12-03)
- Branch `pr-live-tests-windows` at `d0565c946` (signed, on upstream/master `5d6d54150`), worktree `D:\Downloads\gemrb\gemrb-wt\pr-live-tests-windows`. `upstream_check.py lint`: 0 findings.
- Change: guard removed from Test_Map/Test_Movement/Test_SaveGame (Test_Game.cpp is not upstream yet: if [upstream-getpc-onlyalive](/tasks/upstream-getpc-onlyalive.md) merges first, its guard must go too). `tester.cfg` is now `file(GENERATE)`d per config into `$<TARGET_FILE_DIR:gemrb_core>` (the tests' working dir, where tests/resources is copied) with `PluginsPath = $<TARGET_FILE_DIR:BAMImporter>`; `LiveGameFixture.h` reads `tester.cfg`. Not folded with [upstream-ctest-multiconfig](/tasks/upstream-ctest-multiconfig.md): different lines, independent.
- Verified: builds `pr-live-tests-windows` (OpenGL) and `pr-live-tests-windows-none` (`-DOPENGL_BACKEND=None`) via `tools/gemrb_build.py`: live suites MapTest 4, MovementTest 9, BumpTest 6, TraversabilityLiveTest 9, SaveGameTest 8 (skipped, no ini) all pass; 280 passed, only the 2 known VFS failures. The local shims were inert: the guard is gone (so the injected define does nothing) and `<build>/tester.cfg` no longer exists (so `fix_tester_cfg` returns).
- `/code-review medium` (8 findings): reworded the commit message (the Xcode project passes `-DUSE_OPENGL_BACKEND=1` but builds no tests). Left as is, noted: Test_SaveGame's own per-game cfgs are Linux-only (follow-up [upstream-savegame-test-portable](/tasks/upstream-savegame-test-portable.md)); plugin DLL deps on AppVeyor's PATH and whether AppVeyor's `ctest -C Release` starts Test_gemrb_core at all (see upstream-ctest-multiconfig) are for the PR's CI; tester.cfg inside the macOS app bundle sits next to the already-copied test resources; no target dependency from Test_gemrb_core on plugins (pre-existing); VS debugger working dir (nit); `$<TARGET_FILE_DIR:BAMImporter>` is meaningless but unused with STATIC_LINK.
- Drafts: `D:\Downloads\gemrb\pr-text\issue-live-tests-windows.md`, `pr-live-tests-windows.md`.

Reopened (user, 2026-12-05): not pushed until the bug and the fix are verified for real, per "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). Check the evidence above against it: reproduce on a stock setup through the shipped code path with the real trigger, show the fix on that same path (before and after), record both here, rebase onto current upstream/master and rerun `tools/upstream_check.py lint`. If it cannot be verified, set `needs-user` asking for what is missing, or close it.

## Verified for real (2026-12-05)
- Rebased onto upstream/master `e4bb74900`: `pr-live-tests-windows` is now `f22dbac1e` (signed, clean rebase, no code change). `upstream_check.py lint`: 0 findings. No guard left in `gemrb/tests` (`git grep`).
- Stock setup, as a maintainer on Windows meets it: VS 2022 + vcpkg x64-windows, `-DUSE_TESTS=ON`, out-of-source, RelWithDebInfo. The local shim is gone from the build: `cmake -U CMAKE_PROJECT_INCLUDE` (no `gemrb_live_tests.cmake`, full rebuild), the stale `<build>/tester.cfg` deleted, `fix_tester_cfg` not used. The real path is upstream's own `ctest -C RelWithDebInfo -V` in the build folder, with this PC's `NoDefaultCurrentDirectoryInExePath` cleared from the environment (a stock shell does not set it; with it, ctest cannot start Test_gemrb_core at all). Same build folder for all three runs; logs in `D:\Downloads\gemrb\gemrb-build\pr-live-tests-windows-{before,guardonly,after}-ctest.log`.
- Before (upstream/master): Test_gemrb_core runs 197 tests from 22 suites, no MapTest/MovementTest/BumpTest/TraversabilityLiveTest/SaveGameTest (compiled out by the guard). Only VFSTest.MakeDirectories/RemoveDirectoryW fail (known, separate).
- Bug the fix addresses (master + only the guard removed from the three test files): MapTest, MovementTest, TraversabilityLiveTest, BumpTest each fail in `SetUpTestSuite()` with "Plugin Loading Failed, check path..." (PluginsPath = `<build>/gemrb/plugins`, plugins are in `plugins/RelWithDebInfo`).
- After (PR branch): 233 tests from 28 suites; MapTest 4, MovementTest 9, TraversabilityLiveTest 9, BumpTest 4 (6 before the rebase: upstream changed its instantiation) pass, SaveGameTest 8 skipped (no `saveTesting.ini`); only the 2 known VFS failures. Generated `gemrb/RelWithDebInfo/tester.cfg` has `PluginsPath = <build>/gemrb/plugins/RelWithDebInfo`.
- Same after-run on `pr-live-tests-windows-none` (`-DOPENGL_BACKEND=None`, AppVeyor's default, also shim removed and rebuilt): identical results (`...-none-after-ctest.log`).
- Not verifiable here, stated in the PR text as such: Linux (single-config, same paths one folder lower) and macOS; the PR's CI runs are the check. PR draft updated with the before/guard-only/after evidence.
