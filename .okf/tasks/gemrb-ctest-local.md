---
type: task
title: 'GemRB unit tests do not pass cleanly on our Windows builds'
description: 'With -DUSE_TESTS=ON, ctest cannot start Test_gemrb_core (it is called by bare name), and run by hand two VFS tests fail (MakeDirectories, RemoveDirectory). Same on unmodified master code, so every upstream PR check reports a failure that is not ours.'
status: draft
task_state: done
priority: 6
size: S
depends_on: [/tasks/gemrb-source-build.md]
touches: [tools/gemrb_build.py, .okf/reference/gemrb-source-build.md, .okf/reference/gemrb-upstream-mrs.md]
tags: [gemrb, upstream, build, testing]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-01T22:10:00Z
---

# GemRB unit tests do not pass cleanly on our Windows builds

## Goal
The pre-submission step "run the tests" of [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) gives a clean pass on unmodified master, or the known failures are explained.

Result (2026-12-03): `tools/gemrb_build.py <source> <name> --only test` runs the tests and passes on master with the 2 VFS failures listed as known (an upstream `MakeDirectories` bug on the system drive); ctest stays broken by an upstream CMake bug. Both filed as upstream PR tasks.

## Context
- Seen 2026-12-01 on `gemrb-build\pr-upstream-fullscreen-window-size` and `gemrb-build\pr-upstream-fullscreen-cursor` (master 1900789bd, VS 2022 generator, RelWithDebInfo): `ctest -C RelWithDebInfo --test-dir <build>` passes 6 of 7. `Test_gemrb_core` fails in 0.1 s with "The system cannot find the file specified": its command line is the bare name `Test_gemrb_core`, while the other six get the full path `...\gemrb\RelWithDebInfo\Test_<x>.exe` (see `Testing\Temporary\LastTest.log`). The exe exists in that folder.
- Run by hand from `<build>\gemrb\RelWithDebInfo` with `<build>\gemrb` on `PATH`: 193 of 197 pass, 2 skipped, and `VFSTest.MakeDirectories` and `VFSTest.RemoveDirectoryW` fail (`Test_VFS.cpp` lines 174-197: `MakeDirectories(newDirectoryPath)`, also with an umlaut path). Run from another folder, 28 more fail (they read test files relative to the working folder).
- Upstream's AppVeyor build uses an in-source build (`-DINSOURCEBUILD=1`) with the VS 2019 generator; ours is out of tree. That may be the whole difference.

## Done when
`gemrb_build.py` has a way to run the tests that passes on unmodified master (or prints the known failures as such), and the reference says how.

## Progress (2026-12-03)
- **ctest**: upstream registers `Test_gemrb_core` for MSVC as `cmake -E env PATH=<build>/gemrb;... Test_gemrb_core` (gemrb/CMakeLists.txt ~228). The plugin tests use the full path. The bare name is found only through Windows' current-directory search (WORKING_DIRECTORY is the exe's folder); Claude Code shells set `NoDefaultCurrentDirectoryInExePath=1`, which turns it off (corrected 2026-12-04: not the generator; AppVeyor's VS build passes). Upstream fix: [upstream-ctest-multiconfig](/tasks/upstream-ctest-multiconfig.md).
- **VFS failures**: `MakeDirectories` calls `_wmkdir` on each prefix, starting with `C:`. `mkdir("C:")` gives EACCES (13), while `D:` and existing folders give EEXIST, so any absolute path on the system drive fails, and `%TEMP%` is on C:. With `TEMP`/`TMP` on D:, all 17 `VFSTest.*` pass. This is probably also why gemrb.exe started from a C: folder aborts on the cache directory. Upstream fix: [upstream-makedirectories-drive-root](/tasks/upstream-makedirectories-drive-root.md).
- **Tool**: new `--only test` step in `tools/gemrb_build.py` (`run_tests`) runs every `Test_*.exe` by full path from gemrb_core's folder with `<build>\gemrb` on PATH, appends the gtest output to the build log and fails only on failures not in `KNOWN_FAILURES` (or a crash or missing summary). On `pr-upstream-fullscreen-cursor` (master 1900789bd plus one unrelated commit): `test ok (7 exes, 252 passed, 2 known failures, 0 new)`. Documented in [Building GemRB from source](/reference/gemrb-source-build.md), "Unit tests"; the pre-submission step in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) now uses it.
