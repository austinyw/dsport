---
type: task
title: 'Check DS1 encumbrance against the strmod.2da weight allowance'
description: 'strmod.2da now carries the PHB weight allowance (STR 10: 40 lb), and GemRB halves a PC''s speed above it and stops them above twice it. Find whether DS1 has encumbrance at all and match it.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tools/rules.py, tests/scenarios/, .okf/gameplay/character-rules.md]
tags: [rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T18:20:00Z
---

# Check DS1 encumbrance against the strmod.2da weight allowance

## Goal
Party movement speed follows DS1's encumbrance rule, or ignores weight if DS1 has none.

Result (2026-12-02): DS1 has no weight slowdown. DSUN.EXE's STR carry table (file 0x490a0, PHB allowance and max press in tenths of a lb, STR 18 = 185/330) is only used to refuse an item move above the max press ("Too heavy a load to carry"); its linear slowdown function has no caller. `tools/rules.py` now writes WEIGHT_ALLOWANCE = that max press from the exe (STR 10: 115 lb), so GemRB keeps full speed for every load DS1 allows. Scenario `encumbrance` (95 lb on STR 10: factor 1; 135 lb: factor 2), `strength_bonus` updated. The factor is computed from the engine's own IE_ENCUMBRANCE and GetMaxEncumbrance (GUIScript has no walk-speed getter). Details: [Character rules](/gameplay/character-rules.md). Refusal port filed as [ds-carry-refusal](/tasks/ds-carry-refusal.md).

## Context
- [Strength bonus table](/tasks/strength-bonus-table.md) (2026-12-02) writes `strmod.2da` WEIGHT_ALLOWANCE from PHB Table 1 (STR 3: 5 lb, 10: 40, 16: 70, 18: 110, 19: 485, 25: 1535); DSUN.EXE has no such table next to its STR to-hit/damage tables. Before that the demo stub gave 0 above STR 14.
- GemRB `Actor::GetEncumbranceFactor`: weight <= allowance normal speed, <= 2x half speed, above that cannot move (party members only; `encmod.2da` scales it by kit). Item weights are DS weight tenths / 10 (lb).
- At the time, `strength_bonus` saw a fresh STR 14 PC carry 1 lb of 55. A mid-game fighter in armour with STR 10 may be at half speed.
- [Character rules](/gameplay/character-rules.md); `ref/opends/docs/reference/rules-tables.md`.

## Approach
Look for a weight/encumbrance check in DSUN.EXE (inventory weight sum compared with a STR-indexed value; movement or "overloaded" message). If DS1 has none, raise WEIGHT_ALLOWANCE to a value no party reaches (or set it per the exe rule if found).

## Done when
A scenario gives a PC a heavy DS1 load and checks the speed factor GemRB applies matches the DS1 rule.
