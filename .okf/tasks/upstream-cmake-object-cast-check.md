---
type: task
title: 'Upstream issue: PERMITS_OBJECT_TO_FUNCTION_CAST check never compiles'
description: 'The CHECK_CXX_SOURCE_COMPILES snippet in config.cmake has no main() and a statement at namespace scope, so it always fails and HAVE_FORBIDDEN_OBJECT_TO_FUNCTION_CAST is always set on non-Windows. Report it upstream.'
status: draft
task_state: done
priority: 8
size: S
depends_on: []
touches: []
tags: [gemrb, upstream, build, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T20:40:00Z
---

# Upstream issue: PERMITS_OBJECT_TO_FUNCTION_CAST check never compiles

## Context
- Found while answering review on #2594 (round 1). `cmake/modules/config.cmake` (non-Windows) tests `typedef void *(* voidvoid)(void); void *object = 0; voidvoid function; function = (voidvoid) object;` with no `main()`, and the assignment sits at namespace scope.
- WSL GCC 15 configure of master: `CMakeConfigureLog.yaml` shows `error: 'function' does not name a type`; `PERMITS_OBJECT_TO_FUNCTION_CAST` is empty with GCC and Clang, so `HAVE_FORBIDDEN_OBJECT_TO_FUNCTION_CAST` is always defined. Its only user is `gemrb/core/PluginLoader.cpp` (lines 23, 47), which then always takes the "forbidden" path: probably harmless (that path is the portable one), so this is about a misleading check.
- Unrelated to #2594: its own issue ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md)).

## Steps
1. Read what `PluginLoader.cpp` does on each path; decide whether to suggest fixing the snippet (wrap in `int main() { ... }`) or dropping the check.
2. Draft the issue in `D:\Downloads\gemrb\pr-text\issue-cmake-object-cast-check.md` and a `-submit` task for the user.

## Result
Issue only, no branch: `PluginLoader.cpp` always takes the portable `memcpy` path, so the draft (`D:\Downloads\gemrb\pr-text\issue-cmake-object-cast-check.md`) suggests dropping the check (plus `cmake_config.h.in`, the `#else` branch and `<cassert>`) over fixing the snippet, and lets the maintainers choose; [upstream-cmake-object-cast-check-submit](/tasks/upstream-cmake-object-cast-check-submit.md) opens it.
