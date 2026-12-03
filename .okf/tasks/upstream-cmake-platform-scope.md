---
type: task
title: 'Upstream issue/PR: Amiga and Vita path overrides never reach config.h'
description: 'cmake/Helpers.cmake includes platforms/amiga/amiga.cmake and platforms/vita/vita.cmake inside FUNCTION(CONFIGURE_*_SPECIFICS), so their plain SET() of FONTS_DIR, DATA_DIR, SYSCONF_DIR, CMAKE_CXX_FLAGS and others is lost when the function returns.'
status: draft
task_state: open
priority: 4
size: S
depends_on: [/tasks/upstream-efx-configure-order.md]
touches: [gemrb-wt/pr-cmake-platform-scope]
tags: [gemrb, upstream, build, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:59:00Z
---

# Upstream issue/PR: Amiga and Vita path overrides never reach config.h

**Upstream workflow (user decision, 2026-12-01):** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md): change, test, commit on `pr-<slug>` ready to push to `origin`, `/code-review medium`, `tools/upstream_check.py lint` exit 0, issue + PR text in `D:\Downloads\gemrb\pr-text\`, then `needs-user`.

## Goal
Amiga and Vita builds get the paths and flags their platform files set.

## Context
- Found by `/code-review medium` on [upstream-efx-configure-order](/tasks/upstream-efx-configure-order.md) (2026-12-02), not verified by a build. `CONFIGURE_AMIGA_SPECIFICS` / `CONFIGURE_VITA_SPECIFICS` (`cmake/Helpers.cmake` ~571-577) are `FUNCTION`s that `INCLUDE` the platform file, so the platform file's `SET()`s are function-local: e.g. amiga.cmake sets `FONTS_DIR` to `Fonts:_TrueType`, but `config.h` gets the cached default. Same kind of bug as `CONFIGURE_APPLE_SPECIFICS`' `SET(CMAKE_FIND_FRAMEWORK FIRST)`.
- Probably from the same 553ecf48f cleanup; check what the old top-level `CMakeLists.txt` did.
- We cannot build for Amiga or Vita here. Show it with a CMake script mode test or a `message()` probe on Windows (force `AmigaOS`/`VITA` in a throwaway configure), or settle for an issue only if a PR cannot be tested honestly.

## Approach
1. Confirm on master (`git show 553ecf48f~1:CMakeLists.txt` for the old behaviour).
2. Smallest fix: `MACRO` instead of `FUNCTION` for those helpers (check nothing else in them relies on function scope), or `PARENT_SCOPE` in the platform files.

## Done when
A commit on `pr-cmake-platform-scope` (or an issue text only, if untestable) is ready; `task_state: needs-user`.
