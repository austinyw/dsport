---
type: task
title: 'Profiling with Tracy'
description: 'Build GemRB with its Tracy profiler support and document how to profile the Dark Sun port (area load, script rounds, rendering).'
status: draft
task_state: done
priority: 3
size: M
depends_on: []
touches: [.okf/reference/tracy-profiling.md, tools/tracy/add_zones.py, tools/tracy/buffered-bcs.patch]
tags: [performance, tooling]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T16:30:00Z
---

# Profiling with Tracy

## Goal
A documented way to profile the port with Tracy (https://github.com/wolfpld/tracy): which GemRB build option turns it on, how to attach the Tracy viewer to a running game, and a first profile of the slow spots.

Result (2026-11-28): recipe and first profile in [Profiling with Tracy](/reference/tracy-profiling.md). Area load is dominated by byte-wise BCS parsing (D1RG2A 2.3 s, 0.24 s buffered); follow-ups bcs-buffered-read, area-script-size, script-round-profile.

## Context
- GemRB has Tracy hooks behind a CMake option (look for `TRACY` in the GemRB source's `CMakeLists.txt` / `cmake/`). Our `gemrb.exe` is a prebuilt win32 binary, so this needs a GemRB build from source with the option on.
- Candidate hot spots: area load of the big deduped TIS areas (build-size), the area/creature script rounds (thousands of `CheckVariable` per tick in run.log), dialog start.

## Approach
1. Find the option and its dependencies; build GemRB with it in a separate build folder, not over the shipped binary.
2. Profile entering D1RG27 and a busy area; note the top zones.
3. Write the recipe into `.okf/reference/tracy-profiling.md`; file follow-up tasks for anything worth fixing.

## Done when
The recipe is in the bundle and a profile of one area load has been read and summarised there.

## Depends on
- Nothing.
