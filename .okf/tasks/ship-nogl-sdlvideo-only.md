---
type: task
title: 'ship-nogl: reuse ship-install and build only its SDLVideo plugin'
description: 'Make ship-nogl-install a copy of ship-install with its own SDLVideo.dll, instead of a second full build folder, since the OpenGL setting reaches only SDLVideo.'
status: draft
task_state: rejected
parent: gemrb-live-mcp
priority: 7
size: S
depends_on: [/tasks/build-time-usage-survey.md]
touches: [tools/gemrb_build.py, .okf/reference/gemrb-source-build.md]
tags: [build, performance]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T07:45:00Z
---

# ship-nogl: reuse ship-install and build only its SDLVideo plugin

## Why
Checked 2026-12-12 in the `ship` tree: `OPENGL_BACKEND` adds the global define `USE_OPENGL_API`
(`cmake/Helpers.cmake` `CONFIGURE_OPENGL`), which only `plugins/SDLVideo` (SDL20Video.cpp, OpenGLEnv.h,
GLSLProgram.cpp) reads, plus the `Shaders` resource folder. A global define still changes every target's flags,
so `gemrb-build\ship-nogl` recompiles everything once. Do this only if
[build-time-usage-survey](/tasks/build-time-usage-survey.md) shows `ship` rebuilds are frequent.

## Do
- Build `ship-nogl` with only the SDLVideo target (`cmake --build ... --target SDLVideo`), or keep the folder but
  copy every other binary from `ship-install`. Check that the two `gemrb_core.dll` builds really are interchangeable
  (no other `#ifdef` on the define, the same exports).
- Keep `SOURCE.txt` and the harness's commit check (it uses `ship-nogl-install` only while its commit equals
  `ship-install`'s).
- The dummy-video scenarios (`harness.py` "video: dummy") must pass on the result.

## Done when
`ship-nogl-install` is made without a second full build, and the dummy-video scenarios pass on it.

## Rejected (build-time-usage-survey, 2026-12-12)
All GemRB builds (full and incremental, every folder) took ~1.8 h a week against ~78 h of game builds; see the table in [build-time-usage-survey](/tasks/build-time-usage-survey.md). Speed up Stage A first ([stage-a-last-good-seed](/tasks/stage-a-last-good-seed.md)).
