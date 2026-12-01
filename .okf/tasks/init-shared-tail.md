---
type: task
title: 'Shared action tails of area init paths'
description: 'Every path of an area init repeats the same ~35 trigger-arm SetGlobals (D1RG0B: 10k SetGlobals in 343 blocks, 88% of its 1.8 MB BCS is responses); run the common tail once.'
status: draft
task_state: done
priority: 4
size: M
depends_on: [/tasks/area-script-size.md]
touches: [tools/translate/bafbuild.py, tools/gen_ids.py, gemrb/override/trigger.ids, tests/scenarios/use_toggle.json]
tags: [performance, scripts]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T03:00:00Z
---

# Shared action tails of area init paths

## Goal
Area scripts whose init paths no longer each carry the same long list of trigger-arm actions.

**Result (2026-12-01):** neither option A nor B: a shared suffix barely exists (~20%). `bafbuild.ArmSets` groups each init's arms into atoms, a path sets a bitmask, `BitCheck` blocks with `Continue()` at the top of the script set them on the next tick. BCS D1RG0B 1.55 → 0.66 MB, D1RG1D 1.39 → 0.60 MB, D1RG28 0.89 → 0.17 MB, all BCS 17.3 → 14.6 MB. Scenario `init_arm_sets`; `use_toggle` now blocks its greeting with `pre_globals`. Details in [translator internals](/translation/translator-internals.md).

## Context
- Found by [Giant area scripts](/tasks/area-script-size.md) (2026-12-01): after its fixes, the largest BCS files are responses, not conditions. D1RG0B.BCS: conditions 214 KB, responses 1.59 MB; 10,373 of its 12,184 actions are SetGlobal, ~30 per block, mostly `TA…`/`TU…`/`TW…` handler arms (bafbuild `InitBuilder`, path splitting). D1RG1D, D1RG28, D1RG0B03 look the same. One BCS action costs ~150 bytes (three empty objects), a trigger ~55.
- Each path is a block (one block per tick), so the arms are copied into every path that reaches them.

## Approach
- Measure first: for each unit, the longest action suffix that all (or most) of its paths share.
- Option A: cut before the shared tail (`InitBuilder.cut`): the tail runs as its own resume point on the next tick. Costs one tick; check the scenarios that test init timing (`read_orders`, area entry greetings).
- Option B: arm through one variable per handler set instead of one SetGlobal per handler (changes the dispatch guards; larger).

## Done when
D1RG0B/D1RG1D/D1RG28 BCS sizes measured before and after, all scenarios pass.

## Depends on
- [Giant area scripts](/tasks/area-script-size.md) (same file).
