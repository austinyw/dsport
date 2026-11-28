---
type: task
title: 'Script round profile'
description: 'Profile area/creature script rounds with Tracy in a busy area with no opening dialog; find the costly triggers.'
status: draft
task_state: open
priority: 4
size: S
depends_on: []
touches: [.okf/reference/tracy-profiling.md]
tags: [performance, tooling, scripts]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T17:00:00Z
---

# Script round profile

## Goal
Know what a script round costs per tick and which triggers or actions dominate it.

## Context
- [Profiling with Tracy](/reference/tracy-profiling.md) has the build and run recipe. The first profile (D1RG27) opened Mow's greeting dialog, which paused script rounds, so nothing was measured.
- `Trigger::Evaluate` carries the trigger id and `ExecuteAction` the action id as zone values (`tracy-csvexport -u`, column `value`), so time per id can be summed.
- Choose an area with many actors and no in-sight greeting near the start position (or clear the greeting's global in `start.globals`).

## Done when
The reference has a per-tick cost and the top triggers/actions for one busy area. Anything worth fixing becomes a task.

## Depends on
- Nothing.
