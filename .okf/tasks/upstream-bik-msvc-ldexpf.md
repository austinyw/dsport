---
type: task
title: 'Upstream PR: BIKPlayer is never built with MSVC'
description: 'BIKPlayer/CMakeLists.txt only adds the plugin if CHECK_FUNCTION_EXISTS("ldexpf") passes; MSVC declares ldexpf inline in its headers, so the check fails and Windows builds silently have no Bink player. Configuring with -DHAVE_LDEXPF=1 builds and plays Bink fine.'
status: draft
task_state: done
parent: upstream-bik-rdft-channels
priority: 9
size: S
touches: [gemrb-wt/pr-bik-msvc-ldexpf]
tags: [gemrb, upstream, movies, build, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Upstream PR: BIKPlayer is never built with MSVC

**Upstream workflow (user decision, 2026-12-01):** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md).

## Goal
Windows (MSVC) builds of GemRB include the BIKPlayer plugin, so IWD2 and other Bink movies play.

Result (2026-12-05): `pr-bik-msvc-ldexpf` uses `CHECK_SYMBOL_EXISTS("ldexpf" "math.h")`; verified on MSVC before/after (no plugin and PlayMovie -1, then BIKPlayer builds and plays a 12 s Bink movie); `/code-review medium` found one nit (stale cache in old build dirs, noted in the PR text); texts in `D:\Downloads\gemrb\pr-text\{issue,pr}-bik-msvc-ldexpf.md`; push in [upstream-bik-msvc-ldexpf-submit](/tasks/upstream-bik-msvc-ldexpf-submit.md).

## Context
- Found in [upstream-bik-rdft-channels](/tasks/upstream-bik-rdft-channels.md) (2026-12-05): a `tools/gemrb_build.py` build of upstream 722720dd5 had no `BIKPlayer.dll`, and `CMakeCache.txt` had `HAVE_LDEXPF:INTERNAL=` (empty). `cmake/modules/config.cmake:16` runs `CHECK_FUNCTION_EXISTS("ldexpf" HAVE_LDEXPF)`, which links against a declared-by-hand symbol; MSVC's `ldexpf` is an inline in `<math.h>`, so it fails. `gemrb/plugins/BIKPlayer/CMakeLists.txt` wraps `ADD_GEMRB_PLUGIN` in `if(HAVE_LDEXPF EQUAL 1)`.
- With `-DHAVE_LDEXPF=1` the plugin builds without warnings and plays BIKi movies (both audio variants) under OpenAL and SDLAudio.
- Check whether the shipped Windows release (AppVeyor artifacts, our `ship` binary) has `BIKPlayer.dll`; if not, IWD2 movies never play on Windows.

## Approach
1. Confirm on a fresh MSVC configure and check the upstream Windows release artifacts.
2. Use `check_symbol_exists(ldexpf "math.h" HAVE_LDEXPF)` (handles inline/macro functions), or drop the check if every supported compiler has `ldexpf` (C99/C++11).
3. Build on Windows and play a Bink movie.

## Done when
A commit on `pr-bik-msvc-ldexpf` is ready to push; the work task ends `done` and [upstream-bik-msvc-ldexpf-submit](/tasks/upstream-bik-msvc-ldexpf-submit.md) carries the push (per "Who does what" in the conventions).

## Results (2026-12-05)
- **Commit** `cmake: check for ldexpf as a symbol, so MSVC builds BIKPlayer` on `pr-bik-msvc-ldexpf` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-bik-msvc-ldexpf`, base upstream/master e4bb74900): `cmake/modules/config.cmake` drops `CHECK_FUNCTION_EXISTS("ldexpf" ...)` and adds `INCLUDE (CheckSymbolExists)` + `CHECK_SYMBOL_EXISTS("ldexpf" "math.h" HAVE_LDEXPF)` with a one-line why comment. The gate was added in af9ad8b94 (2016, "c99/posix2001 and irix chokes on it"), so it is kept, not dropped.
- **Bug, stock path**: fresh `tools/gemrb_build.py` configure of e4bb74900 (MSVC 19.44): `HAVE_LDEXPF:INTERNAL=` empty, `CMakeError.log` has `LNK2019: unresolved external symbol ldexpf`; install has 44 plugin DLLs, no `BIKPlayer.dll`. Upstream's own AppVeyor master build (build-5102, job 2h5yjegfqib2unuj, VS 2019) logs `Looking for ldexpf - not found` and builds 88 plugin DLLs with no BIKPlayer, so the official Windows bot binaries lack the Bink player. GitHub release v0.9.5 has no assets (Windows zips go to SourceForge botbins from AppVeyor).
- **Fix**: fresh configure `HAVE_LDEXPF:INTERNAL=1`, 45 plugins incl. `BIKPlayer.dll` (only the generic D9025 `/DNDEBUG` flag warnings every plugin gets).
- **Play test** (demo game copy, `GemRB.PlayMovie("TESTMOV", 1)` timed in `Start.py`, Pool of Radiance `death.bik` (RDFT stereo, ~12 s) as `movies/TESTMOV.mve`, hidden desktop; scratch `build/biktest.py`, not kept): base build: `Couldn't find 'TESTMOV'... Tried TESTMOV.mve`, PlayMovie returns -1 after 0.00 s. Fix build: `Loaded plugin "BIK Video Player"`, `Found 'TESTMOV.mve'`, returns 0 after 12.67 s (OpenAL); SDLAudio 24.76 s, which is the RDFT half-speed bug [upstream-bik-rdft-channels](/tasks/upstream-bik-rdft-channels.md) fixes, not this change.
- **Unit tests** (`-DUSE_TESTS=ON`, `gemrb_build.py --only test`): 280 passed, 2 known VFS failures, 0 new.
- `tools/upstream_check.py lint`: 0 findings. No C++ changed, so clang-format does not apply.
- Existing build dirs keep their cached empty `HAVE_LDEXPF` (CMake does not rerun a check whose variable is defined); a fresh configure or deleting the cache entry picks the fix up. Not worth a PR line.
- IWD2 (the IE game with Bink movies) is not installed here; the test movie is a stock Bink 1 (`BIKi`) file from another game.
