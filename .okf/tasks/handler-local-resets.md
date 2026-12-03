---
type: task
title: 'Shared local-variable resets in handler paths'
description: 'Every path of a handler repeats the same SetGlobal("L<chunk>F<nn>"/"L<chunk>N<nn>",0) resets (D1RG28 TP1309: 46 per path, 3 paths); share them like ArmSets does for trigger arms.'
status: draft
task_state: done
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

## Result (2026-12-02)
- Measured first (same commit, before the change): 28,020 of 282k BAF lines were local resets `SetGlobal("L<chunk>[FNB]<nn>","GLOBAL",0)`.
- `bafbuild.shared_resets` + `units_baf`: the resets that lead every unit-0 path of a handler or init move into one entry block (same guard, resets, `Continue()`) above the path blocks. Why that keeps order and tick (GemRB queues SetGlobals outside IWD2, a continued block adds to the same queue without `Stop()`) and when it is applied (path conditions cover every case, all translate, dialog waits agree, it saves actions): [translator internals](/translation/translator-internals.md), "Shared local resets".
- Sizes (worktree builds of the same commit): reset lines 28,020 -> 18,997; D1RG28 BCS 187,028 -> 169,528 B; all BCS 20,906,937 -> 19,801,803 B (-1.1 MB, -5.3%).
- Edge left: GemRB's `lastResponseBlock` no-interrupt check now sees the entry block (a different path of the same handler matching while the queue still runs does not interrupt it). No current case known.
- No new scenario: a size change with the same behaviour; `tools/harness.py --all` 107/107 passed. Remaining resets: [handler-local-resets-rest](/tasks/handler-local-resets-rest.md).
