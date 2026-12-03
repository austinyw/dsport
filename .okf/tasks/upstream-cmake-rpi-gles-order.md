---
type: task
title: 'Upstream issue/PR: Raspberry Pi GLES setup runs after CONFIGURE_OPENGL'
description: 'CONFIGURE_RPI_SPECIFICS sets OPENGL_BACKEND=GLES and forces SDL_BACKEND=SDL2, but CONFIGURE_TARGET_PLATFORM_SPECIFICS runs after CONFIGURE_SDL and CONFIGURE_OPENGL, so the first configure on a Pi finds no GLES libraries; only a second configure uses the cached values.'
status: draft
task_state: open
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
A commit on `pr-cmake-rpi-gles-order` (or an issue text only, if untestable) is ready; `task_state: needs-user`.
