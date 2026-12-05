---
type: task
title: 'Upstream PR: BIKPlayer is never built with MSVC'
description: 'BIKPlayer/CMakeLists.txt only adds the plugin if CHECK_FUNCTION_EXISTS("ldexpf") passes; MSVC declares ldexpf inline in its headers, so the check fails and Windows builds silently have no Bink player. Configuring with -DHAVE_LDEXPF=1 builds and plays Bink fine.'
status: draft
task_state: proposed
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

## Context
- Found in [upstream-bik-rdft-channels](/tasks/upstream-bik-rdft-channels.md) (2026-12-05): a `tools/gemrb_build.py` build of upstream 722720dd5 had no `BIKPlayer.dll`, and `CMakeCache.txt` had `HAVE_LDEXPF:INTERNAL=` (empty). `cmake/modules/config.cmake:16` runs `CHECK_FUNCTION_EXISTS("ldexpf" HAVE_LDEXPF)`, which links against a declared-by-hand symbol; MSVC's `ldexpf` is an inline in `<math.h>`, so it fails. `gemrb/plugins/BIKPlayer/CMakeLists.txt` wraps `ADD_GEMRB_PLUGIN` in `if(HAVE_LDEXPF EQUAL 1)`.
- With `-DHAVE_LDEXPF=1` the plugin builds without warnings and plays BIKi movies (both audio variants) under OpenAL and SDLAudio.
- Check whether the shipped Windows release (AppVeyor artifacts, our `ship` binary) has `BIKPlayer.dll`; if not, IWD2 movies never play on Windows.

## Approach
1. Confirm on a fresh MSVC configure and check the upstream Windows release artifacts.
2. Use `check_symbol_exists(ldexpf "math.h" HAVE_LDEXPF)` (handles inline/macro functions), or drop the check if every supported compiler has `ldexpf` (C99/C++11).
3. Build on Windows and play a Bink movie.

## Done when
A commit on `pr-bik-msvc-ldexpf` is ready to push; `task_state: needs-user`.
