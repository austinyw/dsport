---
type: task
title: 'Shared local-variable resets in handler paths'
description: 'Every path of a handler repeats the same SetGlobal("L<chunk>F<nn>"/"L<chunk>N<nn>",0) resets (D1RG28 TP1309: 46 per path, 3 paths); share them like ArmSets does for trigger arms.'
status: draft
task_state: open
priority: 5
size: M
depends_on: [/tasks/handler-arm-sets.md]
touches: [tools/translate/bafbuild.py]
tags: [performance, scripts]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T18:00:00Z
---

# Shared local-variable resets in handler paths

## Goal
Handler and init paths that no longer each repeat the same block of GPL local-variable resets.

## Context
- Found in [handler-arm-sets](/tasks/handler-arm-sets.md): D1RG28's `CREATE_PICKUP_TRIGGER` handler of object 1309 (GPL 122@0x0001) has 3 paths, each starting with 46 `SetGlobal("L122F00".."L122N03","GLOBAL",0)` before its real actions. Trigger arms are already shared ([translator internals](/translation/translator-internals.md), "Shared trigger arms").
- The resets must run before the path's own actions read those locals (same tick), so the ArmSets next-tick trick does not fit as is. Options: one reset block per chunk at the handler's entry guarded by the trigger variable, ending in `Continue()`; or drop resets of locals the path never reads before writing.

## Approach
Measure first: count repeated reset lines over all `work/ds1/merged/baf` scripts; only worth it if it is a real share of the BCS size.

## Done when
Sizes of D1RG28 and the total BCS measured before and after; all scenarios pass.
