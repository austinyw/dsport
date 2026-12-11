---
type: task
title: 'Area init: queued actions lost on the harness arrival (instant SetGlobals stick)'
description: 'On the first arrival in D1RG1E the init block set its instant SetGlobals (DS_AREA, GN095 = 0) but its queued actions (IncrementGlobal, CreateCreature x6) never ran; rerunning the init in the settled area works. Harness artefact or real play bug?'
status: draft
task_state: in-progress
parent: gap-cond-engine-gnum
priority: 3
size: S
depends_on: []
touches: [tools/harness.py, tools/translate/bafbuild.py, tests/scenarios]
tags: [harness, translation, ds1]
verify: [count_creatures_cap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T13:30:00Z
---

# Area init queue lost on arrival

**Found (agent, 2026-12-10)** in [gap-cond-engine-gnum](/tasks/gap-cond-engine-gnum.md), scenario `count_creatures_cap`.

## What was seen
- `pre_globals` GF691 = 1, GN095 = 255, start D1RG1E [1704, 408]. Init block 98 of `D1RG1E.baf` ran: DS_AREA = 1030 and GN095 = 0 (both instant SetGlobals), but `IncrementGlobal("GN095",..,6)`, `IncrementGlobal("GN123",..,1)` and six `CreateCreature("D1C00150",..)` never ran (GN095 stayed 0, no DS150).
- Not the pickup-check blocks (`!Contains("DI02634","PK2634_n")`): with PK2634_1..3 = 1 it still failed.
- Resetting DS_AREA = 0 (and GN095 = 255) after `ready` reruns the init and every queued action runs.

## Suspects
- The harness's `start.pos` `LeaveAreaLUA` after the arrival (play-test-harness "Scenario settings") clears the area's action queue, like the D1RG1F frozen-start artefact. If so, it only hits scenarios, but any scenario that checks an init's queued actions on arrival would read wrong.
- Or a real-play bug: another block of the area script fires on the next tick and `Stop()`s the queue (the init's trigger arms are inline in this block, not ArmSets).

## Approach
Run the same start with `pos` at the area's default entry (no relocation), or log the area's action queue per tick, to tell the two apart. Fix the harness, or the init (arms delayed / non-instant actions first) if it is real.

## Result (2026-12-11)
Real-play bug in the translator, hidden behind a scenario bug.
1. **Scenario**: `count_creatures_cap` had `pre_globals` at the top level; DSHarness reads it only from `start`, so GF691 and GN095 stayed 0 and the init took its no-spawn path (`ready` vars: GN095 0). The "rerun" set GN095 = 255 itself. Fixed: `pre_globals` moved into `start`, the DS_AREA-reset rerun dropped. `tools/harness.py` `misplaced_start_keys` now fails a run with a start key (`area`, `pos`, `pre_globals`, `globals`, `items`, `actions`, `party`, `save`, `save_by`) at the top level; no other scenario had one.
2. **Translator**: with the inputs right the run still failed (`ready` vars: GN095 26, AL150 unset). GemRB's `Scriptable::AddAction` runs an `instant.ids` action at once when the queue is empty, so the init's side block (`SetGlobal("GN095","GLOBAL",26)`, Continue) changed GN095 during the pass and both spawn blocks below (`Global("GN095","GLOBAL",255)`) failed. `bafbuild.queue_holds`: a `Continue()` block whose instant SetGlobal/SetGlobalTimer/SetGlobalRandom sets a variable a later block of the same `blocks_baf` call reads gets `NoAction()` first, so its actions queue and the later blocks test the pass's values. DS1: 187 holds in 41 scripts. `count_creatures_cap` passes on the real arrival (3/3).
Docs: gemrb-facts (instant on empty queue), translator-internals (side blocks), pitfalls entry rewritten, scenario-format (start keys).
Not covered: the shared-resets entry block and ArmSets blocks are not held (their sets run in the pass; path conditions are computed after the resets, arms are meant to land early).
