---
type: task
title: 'Upstream PR: a fresh CMake configure builds OpenAL without EFX'
description: 'cmake/modules/config.cmake tests OPENAL_INCLUDE_DIR for efx.h before FindDependencies has found OpenAL, so the first configure of a build directory leaves HAVE_OPENAL_EFX_H undefined (no reverb); only a second configure, with the cached path, enables it.'
status: draft
task_state: open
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
