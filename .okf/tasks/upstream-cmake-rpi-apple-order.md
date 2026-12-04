---
type: task
title: 'Upstream issue/PR: RPi GLES defaults apply only on a second configure; Apple CMAKE_FIND_FRAMEWORK is function-local'
description: 'CONFIGURE_RPI_SPECIFICS sets OPENGL_BACKEND/SDL_BACKEND after CONFIGURE_SDL/CONFIGURE_OPENGL already ran, and CONFIGURE_APPLE_SPECIFICS SET(CMAKE_FIND_FRAMEWORK FIRST) is lost at function return.'
status: draft
task_state: done
priority: 5
size: S
depends_on: [/tasks/upstream-cmake-platform-scope.md]
touches: [gemrb-wt/pr-cmake-rpi-apple-order]
tags: [gemrb, upstream, build, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:59:00Z
---

# Upstream issue/PR: RPi GLES defaults and Apple framework search order

**Upstream workflow:** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md); issue + PR text in `D:\Downloads\gemrb\pr-text\`, then `needs-user`.

## Goal
Decide (with evidence) whether these two are real upstream bugs, and file an issue or PR for each that is.

## Context
- **2026-12-02:** the RPi half is done in [upstream-cmake-rpi-gles-order](/tasks/upstream-cmake-rpi-gles-order.md) (branch `pr-cmake-rpi-gles-order`); only the Apple `CMAKE_FIND_FRAMEWORK` part is left here.
- Seen while fixing [upstream-cmake-platform-scope](/tasks/upstream-cmake-platform-scope.md), not verified by a build.
- `CMakeLists.txt` calls `CONFIGURE_SDL` / `CONFIGURE_OPENGL` before `CONFIGURE_TARGET_PLATFORM_SPECIFICS`, whose `CONFIGURE_RPI_SPECIFICS` sets `OPENGL_BACKEND` GLES (internal cache) and forces `SDL_BACKEND` SDL2: on the first configure of an RPi build dir those come too late. Check the pre-553ecf48f top-level `CMakeLists.txt` for the old order.
- `CONFIGURE_APPLE_SPECIFICS` is a `FUNCTION`; its `SET(CMAKE_FIND_FRAMEWORK FIRST)` is lost on return (and comes after `FindDependencies` anyway). Check whether the old top level had it before the `FIND_PACKAGE`s.
- We can't build on RPi or macOS: show it with a forced configure or a `message()` probe, or settle for an issue text.

## Done when
Issue and/or PR texts are ready (commit on `pr-cmake-rpi-apple-order` if a fix is testable); `task_state: needs-user`.

## Result (2026-12-04)
**Apple half: not a bug. Nothing to file upstream, no branch, no texts.** (The RPi half was already done in [upstream-cmake-rpi-gles-order](/tasks/upstream-cmake-rpi-gles-order.md).)
- Yes, the line has no effect: `SET(CMAKE_FIND_FRAMEWORK FIRST)` in `FUNCTION(CONFIGURE_APPLE_SPECIFICS)` (`cmake/Helpers.cmake:556` at upstream cd2140f1a) is lost when the function returns. It would also come after `INCLUDE(FindDependencies)`. Before 553ecf48f (2023-12-18), the top level had `set(CMAKE_FIND_FRAMEWORK FIRST)` inside `IF(APPLE)`, before the `FIND_PACKAGE`s.
- But losing it changes nothing a user would want kept:
  1. `FIRST` is CMake's default on Darwin (`cmake --help-variable CMAKE_FIND_FRAMEWORK`: "This is the default on Darwin"), so a plain macOS configure behaves the same either way.
  2. Both macOS CI jobs pass `-DCMAKE_FIND_FRAMEWORK=LAST` (`.github/workflows/builder.yml:84`, `.circleci/config.yml:26`; added in fc898f19d, 2020-11, "builder: explicitly look at frameworks last"). An old-style top-level normal `set()` hides that cache value. Probe on CMake 3.25 with `-DCMAKE_FIND_FRAMEWORK=LAST`: after the function the value is still `LAST`, but after a top-level `set()` it is `FIRST`. So from 2020 to 2023 CI's `LAST` was silently overridden, and only master's function scope makes it work now. Moving the line back to the top level would break that again.
- Possible cleanup: delete the line and its comment as dead code. I did not file it. It is a one-line change with no behaviour change that we can't build on macOS, and an upstream PR for it would cost a maintainer more time than it saves.
