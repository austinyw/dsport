---
type: task
title: 'Script round profile'
description: 'Profile area/creature script rounds with Tracy in a busy area with no opening dialog; find the costly triggers.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [.okf/reference/tracy-profiling.md, tools/tracy/script_rounds.json, tools/tracy/script_round_stats.py]
tags: [performance, tooling, scripts]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T17:00:00Z
---

# Script round profile

## Goal
Know what a script round costs per tick and which triggers or actions dominate it.

Result (2026-12-01): in D1RG06 (101 actors, no dialog) scripts cost 0.24 ms per AI tick (p95 0.34 ms), about 3.5 ms per second; triggers are nearly all of it (AttackedBy 48 %, Global 38 %, See 7.5 %). Nothing worth fixing; numbers and recipe in [Profiling with Tracy](/reference/tracy-profiling.md#script-rounds-in-d1rg06-script-round-profile-2026-12-01).

## Context
- [Profiling with Tracy](/reference/tracy-profiling.md) has the build and run recipe. The first profile (D1RG27) opened Mow's greeting dialog, which paused script rounds, so nothing was measured.
- `Trigger::Evaluate` carries the trigger id and `ExecuteAction` the action id as zone values (`tracy-csvexport -u`, column `value`), so time per id can be summed.
- Choose an area with many actors and no in-sight greeting near the start position (or clear the greeting's global in `start.globals`).

## Done when
The reference has a per-tick cost and the top triggers/actions for one busy area. Anything worth fixing becomes a task.

## Depends on
- Nothing.
