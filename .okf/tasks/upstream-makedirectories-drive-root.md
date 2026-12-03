---
type: task
title: 'Upstream PR: MakeDirectories fails on Windows for any absolute path on the system drive'
description: 'MakeDirectories mkdirs each prefix, starting with the drive "C:", and _wmkdir("C:") gives EACCES (not EEXIST), so every absolute C:\ path fails. Breaks VFSTest.MakeDirectories/RemoveDirectory and likely the "Unable to create cache directory" abort when gemrb.exe starts from a C: folder.'
status: draft
task_state: open
priority: 5
size: S
depends_on: [/tasks/gemrb-ctest-local.md]
touches: [gemrb-wt/pr-makedirectories-drive-root]
tags: [gemrb, upstream, testing, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T20:00:00Z
---

# Upstream PR: MakeDirectories fails for absolute paths on the system drive

## Goal
`MakeDirectories` creates (or accepts) any absolute Windows path, and `VFSTest.MakeDirectories` / `VFSTest.RemoveDirectory` pass with `%TEMP%` on C:.

## Context
Found by [gemrb-ctest-local](/tasks/gemrb-ctest-local.md) (2026-12-03), verified on the master-based build `pr-upstream-fullscreen-cursor`:
- `MakeDirectories` (core/System/VFS.cpp ~481) splits on `\` and calls `MakeDirectory` for each prefix: `C:`, `C:\Users`, ... `MakeDirectory` (~457) accepts `_wmkdir(...) == 0 || errno == EEXIST`. Python's `os.mkdir` shows the errnos: `C:` gives 13 (EACCES, "Access is denied"), `D:` and `C:\Users` give 17 (EEXIST). So any path on the system drive fails at its first part; on Linux the leading `/` gives an empty first part, which is skipped.
- With `TEMP`/`TMP` set to a D: folder, all 17 `VFSTest.*` pass (`Test_gemrb_core.exe --gtest_filter=VFSTest.*`).
- Probably the same bug: `Interface.cpp:305` aborts with "Unable to create cache directory" when gemrb.exe is started from `C:\Users\austi`, even with the cache folder there (memory note "GemRB launch directory"). Check it with the fix.
- Test typo while there: `TEST(VFSTest, MakeDirectories)` cleans up with `RemoveDirectory(newDirectoryPath)` instead of `umlautPath`, leaving `%TEMP%\test_Ö\ü` behind (Test_VFS.cpp ~182).

## Steps
1. Fix: e.g. skip a drive-only part (`X:`) on WIN32, or treat a failure as success when `DirExists(prefix)`. Keep the change small, follow [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md).
2. Build with `-DUSE_TESTS=ON` and run `tools/gemrb_build.py <src> <name> --only test`; it should report 0 failures (remove the two `KNOWN_FAILURES` entries in `tools/gemrb_build.py` once upstream has the fix).
3. Prepare issue/PR texts in `D:\Downloads\gemrb\pr-text\`, run `/code-review medium <target>`, file the `-submit` task.
