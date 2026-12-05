---
type: task
title: 'Upstream PR: MakeDirectories fails on Windows for any absolute path on the system drive'
description: 'MakeDirectories mkdirs each prefix, starting with the drive "C:", and _wmkdir("C:") gives EACCES (not EEXIST), so every absolute C:\ path fails. Breaks VFSTest.MakeDirectories/RemoveDirectory and likely the "Unable to create cache directory" abort when gemrb.exe starts from a C: folder.'
status: draft
task_state: done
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

**Result (2026-12-03):** branch `pr-makedirectories-drive-root` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-makedirectories-drive-root`, on upstream/master `509e080aa`), 2 signed commits: `VFS: don't try to create the drive in MakeDirectories on Windows` (on WIN32, skip a first part `X:`) and `Test_VFS: remove the umlaut directory created by MakeDirectories` (the `newDirectoryPath` typo). With `%TEMP%` on C:, `tools/gemrb_build.py ... --only test`: 7 exes, 254 passed, 0 failures, no test folders left in `%TEMP%`. `upstream_check.py lint`: 0 findings; clang-format 17 clean. The cache-directory abort (`Interface.cpp` `MakeDirectories(config.CachePath)`) goes through the same code, so an absolute CachePath on C: no longer fails; not launched in-game. Drafts: `D:\Downloads\gemrb\pr-text\issue-makedirectories-drive-root.md`, `pr-makedirectories-drive-root.md`. `KNOWN_FAILURES` in `tools/gemrb_build.py` stays until upstream merges it (filed in [the submit task](/tasks/upstream-makedirectories-drive-root-submit.md)).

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

## Review (2026-12-03)
`/code-review medium` on the two commits: no findings in the change. Pre-existing, outside this PR, unverified and not filed (no effect on dsport): UNC and `\?\` paths still fail the same way; on Windows a path with `/` is not split, so missing parents are not created; `Explode` trims spaces off parts; `MakeDirectory(StringView)` writes a `\0` into the caller's const string. Nits not taken: a WIN32-only test with an explicit drive, checking `RemoveDirectory` results in the tests.

Reopened (user, 2026-12-05): not pushed until the bug and the fix are verified for real, per "Everything verified for real" in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). Check the evidence above against it: reproduce on a stock setup through the shipped code path with the real trigger, show the fix on that same path (before and after), record both here, rebase onto current upstream/master and rerun `tools/upstream_check.py lint`. If it cannot be verified, set `needs-user` asking for what is missing, or close it. Known gap: Check whether the failing VFSTest case hits a stock setup, and show MakeDirectories failing and then working through the engine path a user reaches.

## Verified for real (2026-12-05)
Real trigger: a stock Windows GemRB with a full `CachePath` on `C:`, which the shipped `GemRB.cfg.sample` asks for ("This is the path where GemRB will store cached files, enter the full path."). Engine path: `Interface::Init` -> `MakeDirectories(config.CachePath)` (Interface.cpp:305). Probe: `build/run_cache_probe.ps1` in this worktree (not committed; it writes a cfg `GameType=demo`, `GamePath=<install>\demo` (the demo GemRB ships), `CachePath=<C: folder>\Cache2\`, `AudioDriver=none`, starts `gemrb.exe -c <cfg>` with cwd = the install, kills it after 15 s). C: folder: the session scratchpad under `%TEMP%`, removed afterwards.
- **Before, stock 0.9.5 release** (`ship-install`, `--version` v0.9.5): exit -1, `[Main/FATAL]: Aborting due to fatal error... Unable to create cache directory 'C:\...\GemRB\Cache2'`; the same again with `Cache2` already existing.
- **Before, master** (`pr-bcs-trigger-id-bounds-install`, merged into upstream/master as #2608): the same abort.
- **Control**: 0.9.5 with `CachePath` on `D:` starts the demo (video, KEY importer, GUI scripts) and creates the folder, so the drive is the cause.
- **After, this PR** (rebased onto upstream/master `e4bb74900`, rebuilt `pr-makedirectories-drive-root-install`): same cfg, same C: path, the demo starts and `Cache2` on C: fills with cache files (`btnhor.bam`, `FOGOWAR.BAM`, ...).
- `--only test` on the rebased build: 7 exes, 282 passed, 0 failures, no `test*` folder left in `%TEMP%`. `upstream_check.py lint`: 0 findings. The diff is unchanged by the rebase (VFS.cpp +4, Test_VFS.cpp 1 line), so the 2026-12-03 `/code-review medium` still covers it.
- Drafts updated: the issue now leads with the cfg repro (0.9.5 and master), the PR test section lists the before/after runs. The earlier "launched from C:\Users\austi" note is a different symptom: the default `CachePath=.\Cache2\` is relative and goes through `MakeDirectories` without a drive part, so it is not claimed in the drafts.
