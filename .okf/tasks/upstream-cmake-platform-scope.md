---
type: task
title: 'Upstream issue/PR: Amiga and Vita path overrides never reach config.h'
description: 'cmake/Helpers.cmake includes platforms/amiga/amiga.cmake and platforms/vita/vita.cmake inside FUNCTION(CONFIGURE_*_SPECIFICS), so their plain SET() of FONTS_DIR, DATA_DIR, SYSCONF_DIR, CMAKE_CXX_FLAGS and others is lost when the function returns.'
status: draft
task_state: rejected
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

**Decision (user, 2026-12-04): no.** dsport supports Windows, macOS and Linux only; Amiga and Vita build fixes are not ours to offer. Closed without a PR.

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

## Result (2026-12-02): commit ready, needs-user
- **Branch** `pr-cmake-platform-scope` in `D:\Downloads\gemrb\gemrb-wt\pr-cmake-platform-scope`, stacked on `pr-efx-configure-order` (2e08c98df), one SSH-signed commit: `064ac85c2 cmake: keep the Vita and Amiga platform settings out of function scope` (`cmake/Helpers.cmake`, +6/-6: `CONFIGURE_TARGET_PLATFORM_SPECIFICS`, `CONFIGURE_VITA_SPECIFICS`, `CONFIGURE_AMIGA_SPECIFICS` become `MACRO`s; the Apple/Unix/RPi helpers stay functions, so no change there).
- **Confirmed**: before 553ecf48f, `vita.cmake` was included at top level (flags and libraries worked; its paths never reached `config.h`, which was written earlier). Amiga's file dates from 8c09be396 (2026-11-15) and never worked.
- **Depends on the efx PR**: the paths reach `config.h` only because that PR writes `config.h` after `CONFIGURE_TARGET_PLATFORM_SPECIFICS`. Push/open the efx PR first; rebase this one on master once it merges, or open it noting the base. If the efx PR is rejected, the flags/libs/`GemRB.cfg.sample` parts still hold but the PR text's `config.h` claims must change.
- **Tested** (Windows, MSVC, `tools/gemrb_build.py --only configure`, build dirs `gemrb-build/scope-{efx-configure-order,cmake-platform-scope}-{AmigaOS,VITA}`, removable): Amiga `FONTS_DIR` "Fonts:_TrueType" (was the install prefix); Vita `DATA_DIR` "ux0:data/GemRB/", `SYSCONF_DIR` "ux0:/data/GemRB", `CachePath=ux0:data/GemRB/Cache2/` (were defaults). The Vita configure fails at `vita_build_vpk.cmake` (no Vita SDK) identically before and after. `upstream_check.py lint`: 0 findings. No clang-format needed (CMake only).
- **Review**: the worker run forbids `/code-review`; I reviewed the diff once myself (no locals or `RETURN()` in the new macros, nothing else leaks). A `/code-review medium` on the branch is still owed if the user wants it before pushing.
- **Texts**: `D:\Downloads\gemrb\pr-text\issue-cmake-platform-scope.md`, `pr-cmake-platform-scope.md` (fill in `#<efx PR>`).
- **User**: push `pr-cmake-platform-scope` to `origin` after the efx PR, open the issue, then the PR with `Fixes #<issue>`.
- **Follow-up**: [upstream-cmake-rpi-apple-order](/tasks/upstream-cmake-rpi-apple-order.md).

## Dropped (user, 2026-12-11)
Not submitted: the port builds for neither Amiga nor Vita, so it does not need the fix, and it cannot be verified on a real setup (both rules in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md); the sister PR cmake-rpi-gles-order was dropped the same way). The branch `pr-cmake-platform-scope` and the drafts in `D:\Downloads\gemrb\pr-text\` stay as they are; the steps for the user above no longer apply.
