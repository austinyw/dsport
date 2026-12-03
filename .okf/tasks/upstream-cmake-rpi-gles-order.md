---
type: task
title: 'Upstream issue/PR: Raspberry Pi GLES setup runs after CONFIGURE_OPENGL'
description: 'CONFIGURE_RPI_SPECIFICS sets OPENGL_BACKEND=GLES and forces SDL_BACKEND=SDL2, but CONFIGURE_TARGET_PLATFORM_SPECIFICS runs after CONFIGURE_SDL and CONFIGURE_OPENGL, so the first configure on a Pi finds no GLES libraries; only a second configure uses the cached values.'
status: draft
task_state: done
priority: 4
size: S
depends_on: [/tasks/upstream-efx-configure-order.md]
touches: [gemrb-wt/pr-cmake-rpi-gles-order]
tags: [gemrb, upstream, build, display, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:59:00Z
---

# Upstream issue/PR: Raspberry Pi GLES setup runs after CONFIGURE_OPENGL

**Upstream workflow (user decision, 2026-12-01):** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md): change, test, commit on `pr-<slug>` ready to push to `origin`, `/code-review medium`, `tools/upstream_check.py lint` exit 0, issue + PR text in `D:\Downloads\gemrb\pr-text\`, then `needs-user`.

## Goal
The first configure on a Raspberry Pi builds the GLES backend, as a second one does.

## Context
- Found by `/code-review medium` on [upstream-efx-configure-order](/tasks/upstream-efx-configure-order.md) (2026-12-02), not verified on a Pi. Top-level `CMakeLists.txt`: `CONFIGURE_SDL`, `CONFIGURE_OPENGL`, ..., then `CONFIGURE_TARGET_PLATFORM_SPECIFICS` (which calls `CONFIGURE_RPI_SPECIFICS` on UNIX). Before 553ecf48f the RPi block came first (old `CMakeLists.txt` ~73-81, OpenGL setup ~369-409).
- Same "needs two configures" family as the EFX fix. Moving platform specifics earlier may affect Apple (`CMAKE_FIND_FRAMEWORK`) and `BAKE_ICON`; check each.
- We have no Pi. Prove the order with a throwaway configure that fakes `RPI` (e.g. `-DRPI=...` pre-set in the cache, or a probe `message()`), or file an issue only if a PR cannot be tested honestly.

## Done when
A commit on `pr-cmake-rpi-gles-order` (or an issue text only, if untestable) is ready; `task_state: done`.

## Result (2026-12-02): commit ready, done
- **Branch** `pr-cmake-rpi-gles-order` in `D:\Downloads\gemrb\gemrb-wt\pr-cmake-rpi-gles-order`, based on master 5cc50149b (independent of the efx and platform-scope PRs; `git merge-tree` with `pr-cmake-platform-scope` is clean). One SSH-signed commit `67ea3e5fd cmake: set up the Raspberry Pi before the SDL and OpenGL checks` (+4/-1): `CONFIGURE_RPI_SPECIFICS()` moves from `CONFIGURE_TARGET_PLATFORM_SPECIFICS` to the top-level `CMakeLists.txt` under `IF(UNIX)`, before `CONFIGURE_SDL`. Apple, `BAKE_ICON`, Vita, Amiga don't move.
- **Confirmed** on Windows/MSVC with a throwaway probe (`IF(UNIX OR FAKE_RPI)`, `-DRPI=<existing file>`, `MESSAGE()` in `CONFIGURE_OPENGL`; script was `build/rpi_probe.sh` in the dsport worktree, logs `D:\Downloads\gemrb\gemrb-build\rpi-gles-{before,after}-run{1,2}.log`, removable): master passes `None` on the first configure (summary still prints `OPENGL_BACKEND: GLES`) and `GLES` on the second; with the fix `GLES` both times (then "OpenGLES2 library not found!", expected on Windows). Normal Windows configure (`gemrb_build.py --only configure`, dir `gemrb-build/rpi-gles-order`) passes. `upstream_check.py lint`: 0 findings. CMake only, no clang-format.
- **Review**: `/code-review` is blocked in worker runs; I reviewed the diff once myself (the GCC check only needs `CMAKE_CXX_COMPILER_ID`, set by `project()`; the `SDL_BACKEND` cache FORCE is read by the top-level `${SDL_BACKEND}` since no normal variable shadows it). A `/code-review medium` is still owed if the user wants one before pushing.
- **Texts**: `D:\Downloads\gemrb\pr-text\issue-cmake-rpi-gles-order.md`, `pr-cmake-rpi-gles-order.md` (fill in `#<platform-scope PR>` or drop that line).
- **User**: pushing and opening the issue + PR is [upstream-cmake-rpi-gles-order-submit](/tasks/upstream-cmake-rpi-gles-order-submit.md) (needs-user). Not tested on a real Pi.
- The RPi half of [upstream-cmake-rpi-apple-order](/tasks/upstream-cmake-rpi-apple-order.md) is covered here; that task now covers only Apple.