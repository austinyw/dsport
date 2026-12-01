---
type: task
title: 'GemRB unit tests do not pass cleanly on our Windows builds'
description: 'With -DUSE_TESTS=ON, ctest cannot start Test_gemrb_core (it is called by bare name), and run by hand two VFS tests fail (MakeDirectories, RemoveDirectory). Same on unmodified master code, so every upstream PR check reports a failure that is not ours.'
status: draft
task_state: open
priority: 6
size: S
depends_on: [/tasks/gemrb-source-build.md]
touches: [tools/gemrb_build.py, .okf/reference/gemrb-source-build.md]
tags: [gemrb, upstream, build, testing]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-01T22:10:00Z
---

# GemRB unit tests do not pass cleanly on our Windows builds

## Goal
The pre-submission step "run the tests" of [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) gives a clean pass on unmodified master, or the known failures are explained.

## Context
- Seen 2026-12-01 on `gemrb-build\pr-upstream-fullscreen-window-size` and `gemrb-build\pr-upstream-fullscreen-cursor` (master 1900789bd, VS 2022 generator, RelWithDebInfo): `ctest -C RelWithDebInfo --test-dir <build>` passes 6 of 7. `Test_gemrb_core` fails in 0.1 s with "The system cannot find the file specified": its command line is the bare name `Test_gemrb_core`, while the other six get the full path `...\gemrb\RelWithDebInfo\Test_<x>.exe` (see `Testing\Temporary\LastTest.log`). The exe exists in that folder.
- Run by hand from `<build>\gemrb\RelWithDebInfo` with `<build>\gemrb` on `PATH`: 193 of 197 pass, 2 skipped, and `VFSTest.MakeDirectories` and `VFSTest.RemoveDirectoryW` fail (`Test_VFS.cpp` lines 174-197: `MakeDirectories(newDirectoryPath)`, also with an umlaut path). Run from another folder, 28 more fail (they read test files relative to the working folder).
- Upstream's AppVeyor build uses an in-source build (`-DINSOURCEBUILD=1`) with the VS 2019 generator; ours is out of tree. That may be the whole difference.

## Done when
`gemrb_build.py` has a way to run the tests that passes on unmodified master (or prints the known failures as such), and the reference says how.
