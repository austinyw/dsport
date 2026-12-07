---
type: task
title: 'DS1 translation gap: CLONE / TRAP / PLACE_OBJECT at a computed cell or of a computed object (68 sites)'
description: 'CLONE at a cell held in lnum/gname (51), CLONE of NUMTONAME(lnum) (12), TRAP and PLACE_OBJECT at a computed cell (5).'
status: draft
task_state: done
priority: 4
size: M
depends_on: []
touches: [tools/translate/actions.py, tests/scenarios/clone_getxy_dialog.json]
verify: [clone_getxy_dialog]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: creatures placed at a computed cell

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- `CLONE of object N: creature placed at a computed cell` 51: `CLONE(name(-N), 1, lnum[0], lnum[1], 5, 0)` 24 (rgn08 info point 2647 `GPL210@0x001d`), `gname[1], gname[2]` 6 (rgn0B G1870250 `187@0x2117`), count in lnum 5, `gname[2] + 8` 4.
- `CLONE of a computed object/count` 12: `CLONE(NUMTONAME(lnum[1]), 1, 109, 61, 6, 0)` (S184E627 `184@0x03ec`). `TRAP N: creature placed at a computed cell` 2, `PLACE_OBJECT at a computed cell` 3.
- gname[1]/[2] = the event cell: GemRB can spawn relative to an object (`CreateCreatureObjectOffset(res, Player1, [0.0])`, as GPL124 already does). lnum cells are often set from constants just before (as in [computed-teleport-destinations](/tasks/computed-teleport-destinations.md)).

## Approach
1. Constant-propagate lnum cells set from constants in the same handler (the computed-teleport approach).
2. Event-cell placements -> `CreateCreatureObjectOffset` on the triggering object.
3. NUMTONAME(lnum): expand when lnum takes a few constant values.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.

## Result (2026-12-06)
Updated `tools/translate/actions.py` to persist `GETXY` across dialog states via `_reg_getxy`, fall back to `Player1` (event cell) in `_create_at` and `PLACE_OBJECT` for `(gname[1]+dx, gname[2]+dy)` without a prior `GETXY`, handle `_cell_offset` in `PLACE_OBJECT`, use `_static_object_id` in `CLONE`, and avoid double-logging failed `CLONE`-in-`ACCUM` TODOs. `todo_summary.py`: DS1 **1836 → 1788** sites (-48; `CLONE` computed cell 45→37, `CLONE` computed object/count 12→3, `PLACE_OBJECT` 3→0), DS2 **4689 → 4674** sites (-15). Added and proved `tests/scenarios/clone_getxy_dialog.json` (`--prove`: main FAIL 1/2, branch PASS 2/2 in 15s); DS1 `harness.py --all` 144/144 (815s), DS2 `--all --ds2` 24/24 (737s + 396s reruns of `ds2_death_clone_loot`, `ds2_death_give`).
