---
type: task
title: 'Upstream-PR playbook builds with tools/gemrb_build.py'
description: 'The upstream-PR checklist told sessions to build pr-<slug> by hand, which installs vcpkg''s SDL2.dll and breaks the harness''s click scenarios; point it at gemrb_build.py.'
status: draft
task_state: done
priority: 2
size: S
depends_on: [/tasks/gemrb-source-build.md]
touches: [.okf/reference/gemrb-upstream-mrs.md]
tags: [gemrb, build, upstream, docs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T11:00:00Z
---

# Upstream-PR playbook builds with tools/gemrb_build.py

## Goal
A session that stages an upstream PR builds its GemRB with `tools/gemrb_build.py`, so its install gets the shipped SDL2.dll and the harness's click scenarios work on it.

Result (2026-12-01): steps 0 and 3 of the pre-submission checklist in [GemRB upstream MRs](/reference/gemrb-upstream-mrs.md) now name the tool (with `-DUSE_TESTS=ON` and `ctest` for the unit tests) and say why not to run CMake by hand.

## Context
Found in [gemrb-source-build](/tasks/gemrb-source-build.md): with vcpkg's SDL2.dll, 13 click scenarios fail ([sdl2-vcpkg-clicks](/tasks/sdl2-vcpkg-clicks.md)).

## Done when
The playbook names the tool. Docs only, no scenario run needed.
