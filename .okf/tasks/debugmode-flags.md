---
type: task
title: 'DebugMode flags in tests'
description: 'Learn what each GemRB DebugMode bit does (https://gemrb.org/Manpage.html) and use the right ones for scenario runs and for normal builds.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [tools/build_game.py, tools/harness.py, .okf/testing/]
tags: [harness, debugging]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T16:30:00Z
---

# DebugMode flags in tests

## Goal
The DebugMode bits are documented in the bundle, test runs set the ones the harness needs, and normal play sets none it does not need.

Result: bits documented in [GemRB DebugMode flags](/testing/debugmode-flags.md); the test cfg sets none (the harness reads trace vars in-engine; suite run.log 4.1 -> 1.5 MB), the play cfg keeps 4 in traced builds for dlgtrace.py. Suite 43/43.

## Context
- Now `build_game.py` writes `DebugMode=4` when TRACE is on (dialog trace: every `Setting variable` / `CheckVariable` goes to the log, which the harness parses). That is also why run.log is so large.
- GemRB manpage: https://gemrb.org/Manpage.html (the DebugMode bits and the matching command-line switches).

## Approach
1. List each bit and what it logs; record that in `.okf/testing/` next to the scenario format.
2. Pick the set for scenario runs (enough for the harness, ideally less log than now) and set it in the test cfg only; keep the play cfg quiet.
3. Check that the log volume and timing changes do not change scenario results.

## Done when
The flags are documented, the test and play cfgs use the chosen sets, and the full suite passes.

## Depends on
- Nothing.
