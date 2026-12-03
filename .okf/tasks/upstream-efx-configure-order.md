---
type: task
title: 'Upstream PR: a fresh CMake configure builds OpenAL without EFX'
description: 'cmake/modules/config.cmake tests OPENAL_INCLUDE_DIR for efx.h before FindDependencies has found OpenAL, so the first configure of a build directory leaves HAVE_OPENAL_EFX_H undefined (no reverb); only a second configure, with the cached path, enables it.'
status: draft
task_state: done
priority: 7
size: S
depends_on: []
touches: [gemrb-wt/pr-efx-configure-order]
tags: [gemrb, upstream, audio, openal, build, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:00:00Z
---

# Upstream PR: a fresh CMake configure builds OpenAL without EFX

**Upstream workflow (user decision, 2026-12-01):** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md): change, test, commit on `pr-<slug>` ready to push to `origin`, adversarial self-review (`/code-review medium`), `tools/upstream_check.py lint` exit 0, issue + PR text in `D:\Downloads\gemrb\pr-text\`, then `needs-user`.

## Goal
The first configure of a fresh build directory enables EFX when `efx.h` is there.

## Context
- Found by [upstream-openal-sticky-reverb-error](/tasks/upstream-openal-sticky-reverb-error.md) (2026-12-02): a fresh `tools/gemrb_build.py` build of master a6e366082 logged `[OpenAL]: EFX not available.` and `config.h` had `/* #undef HAVE_OPENAL_EFX_H */`; running the same build again (re-configure) defined it. Same vcpkg tree and `OpenAL32.dll`.
- Cause: `CMakeLists.txt` runs `INCLUDE(config)` (line 110) before `INCLUDE(FindDependencies)` (line 116), and `config.cmake` sets `HAVE_OPENAL_EFX_H` only `IF(OPENAL_INCLUDE_DIR AND EXISTS "${OPENAL_INCLUDE_DIR}/efx.h")`. On a first configure `OPENAL_INCLUDE_DIR` is not set yet. The check came with c80c26e03 ("OpenALAudio: adds support for EFX reverb effect").
- Likely affects every fresh build: CI builders, packagers and anyone building once. Check whether Linux distro packages show EFX (e.g. whether reverb works there) before claiming that in the issue.
- Our own builds: any `gemrb-build/<name>` configured only once has no reverb; this matters for audio tests (see the pitfall in the source task).

## Approach
1. Move the `efx.h` check after OpenAL is found (e.g. into the OpenAL part of `FindDependencies.cmake`, or include `config` after `FindDependencies` if nothing in between depends on the order) and keep `config.h` generated after it.
2. Test: fresh build directory, `config.h` has `HAVE_OPENAL_EFX_H` after one configure; the demo logs no `EFX not available`.

## Done when
A commit on `pr-efx-configure-order` is ready to push; `task_state: needs-user` for the push and PR.

## Result (2026-12-02): commit ready, needs-user
- **Branch** `pr-efx-configure-order` in `D:\Downloads\gemrb\gemrb-wt\pr-efx-configure-order`, one SSH-signed commit on upstream/master a6e366082: `2e08c98df cmake: generate config.h after the dependency and platform checks` (4 files, +10/-8). Texts: `D:\Downloads\gemrb\pr-text\issue-efx-configure-order.md` and `pr-efx-configure-order.md`. Push the branch to `origin`; open the issue first, then the PR with `Fixes #<issue>`.
- **Cause:** a regression from 553ecf48f (2023-12-18, top-level `CMakeLists.txt` cleanup): `INCLUDE(config)` writes `config.h` before `FindDependencies` and `CONFIGURE_TARGET_PLATFORM_SPECIFICS`. Besides `HAVE_OPENAL_EFX_H`, it also drops `BAKE_ICON` (used in `SDL20Video.cpp`) on a first configure.
- **Fix:** `config.cmake` keeps only its checks. It cannot move later, because `CONFIGURE_COMPILER` adds `-Werror -pedantic`, which would change its compile checks, and `CONFIGURE_LINKING` needs `HAVE_DLFCN_H`. The `efx.h` check moved into the OpenAL block of `FindDependencies.cmake`, and `CONFIGURE_FILE(config.h)` moved to after `CONFIGURE_FMT()`. `platforms/apple/CMakeLists.txt` includes `config` only to get `config.h` for Xcode, so it now calls the same `CONFIGURE_FILE` itself (untested: no Mac).
- **Tested** (Windows, MSVC 2022, vcpkg OpenAL Soft): one configure each of master and of the fix, in new build dirs. The two `config.h` files differ only in install paths, `HAVE_OPENAL_EFX_H` and `BAKE_ICON`. The demo on OpenAL (hidden desktop, 12 s) logs `[OpenAL]: EFX not available.` on master and not with the fix. `upstream_check.py lint`: 0 findings. clang-format does not apply (CMake only).
- **Review** (`/code-review medium`): no bug in the change. I reworded the commit message's "rest of config.h unchanged" claim (on Unix, `RPI` now appears on the first configure too). I kept the two-line `CONFIGURE_FILE` duplicated in the Apple file instead of adding a helper. Two older bugs of the same kind are filed: [upstream-cmake-platform-scope](/tasks/upstream-cmake-platform-scope.md), [upstream-cmake-rpi-gles-order](/tasks/upstream-cmake-rpi-gles-order.md).
- **Build dirs:** `gemrb-build\pr-efx-configure-order` (fix) and `gemrb-build\base-efx-configure-order` (master, configured once on purpose; reconfiguring it would define EFX). The baseline GemRB worktree is removed.

## Submitted (2026-12-02)
The user pushed the branch and opened issue https://github.com/gemrb/gemrb/issues/2593 (label `bug`) and PR https://github.com/gemrb/gemrb/pull/2594 (`Fixes #2593`). Checked in [upstream-pr-status-sync](/tasks/upstream-pr-status-sync.md): the issue and PR texts match the drafts. The pushed head is `2e08c98df`, the same as the local branch. SonarCloud: gate passed, 0 issues (`upstream_check.py sonar 2594` exit 0). GitHub Actions show `action_required` (waiting for a maintainer to approve the runs), and AppVeyor is pending. Review comments on the PR become a new task.
