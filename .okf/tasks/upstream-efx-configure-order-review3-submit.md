---
type: task
title: 'PR #2594 review round 3: answer lynx on the IS_ATTRIBUTE_SUPPORTED remark'
description: 'lynx does not follow our remark that platforms/apple never includes Helpers.cmake (thinking of the top-level project). Reply only: the Xcode build phase runs cmake on platforms/apple as its own project, which fails on master. A short session records it.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: [/tasks/upstream-efx-configure-order-review2-submit.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, build, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T22:30:00Z
---

# PR #2594 review round 3: answer lynx on the IS_ATTRIBUTE_SUPPORTED remark

## Context
- lynx, inline on `cmake/Helpers.cmake`, 2026-12-03 21:36Z: "I don't understand the `IS_ATTRIBUTE_SUPPORTED` comment, the file is unconditionally included in the same or higher scope."
- Our round-2 reply said `platforms/apple/CMakeLists.txt` fails on master because `IS_ATTRIBUTE_SUPPORTED` lives in `Helpers.cmake`, "which it never includes". True for that file as its own project: the Xcode project's "Run Script" phase (`platforms/apple/*.xcodeproj`, input `$(SRCROOT)/CMakeLists.txt`, output `$(SRCROOT)/config.h`) runs `cmake "$SRCROOT"` on `platforms/apple`, whose `CMakeLists.txt` only sets `CMAKE_MODULE_PATH` and does `INCLUDE (config)`. `INCLUDE(Helpers)` is only in the top-level `CMakeLists.txt`.
- Rechecked 2026-12-03 on current master (WSL, `cmake -S platforms/apple -B build`): `CMake Error at cmake/modules/config.cmake:33 (IS_ATTRIBUTE_SUPPORTED): Unknown CMake command "IS_ATTRIBUTE_SUPPORTED"`.
- No code change: the reply only explains the path. The Apple breakage itself is [upstream-cmake-apple-project](/tasks/upstream-cmake-apple-project.md).

## Steps
1. The user answers lynx inline from the facts in `D:\Downloads\gemrb\pr-text\review-replies-2594-2596.md` ("round 3").
2. A short session records the reply (and any answer) in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`; a new request from lynx becomes a new work task.

## Outcome (2026-12-03)
The user posted the reply inline (21:49Z). lynx (21:58Z): "Ok, so that's just a hallucination then, since that's not a supported way to build it. The cmake files under platform are just extra modules." So the round-2 remark about the Apple project was wrong in substance: we cited an unsupported, leftover path (the Xcode Run Script) as if it were a build GemRB supports, without checking CI or docs. No code change follows (the `dlfcn.h` removal is what lynx asked for). [upstream-cmake-apple-project](/tasks/upstream-cmake-apple-project.md) is dropped; the lesson is in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). #2594 is otherwise waiting for lynx (no open request).
