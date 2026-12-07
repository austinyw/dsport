---
type: task
title: 'DS1 translation gap: movement and AI actions on a computed object (55 sites)'
description: 'GOXY 23, SET_ALLEGIANCE 9, HUNT 8, TRANSFORM 5, AI disposition 4, FOLLOW/GO/SET_OTHER 6 with a register object or cell.'
status: draft
task_state: done
priority: 5
size: M
depends_on: []
touches: [tools/translate/actions.py, tests/scenarios/goxy_getxy_cell.json, tests/scenarios/ds2_tapestry.json]
verify: [goxy_getxy_cell, ds2_tapestry]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: actions on computed objects

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- `GOXY with a computed cell/object` 23: `GOXY(lnum[0], lnum[1], gname[6])` 6 (rgn03 DS116.baf `GPL206@0x00ce`), `GOXY(gnum[75], gnum[76], gname[6])` 5, `GOXY(gname[1], gname[2], name(-41))` 3, `(gname[1] + 2, gname[2] - 6)` 3.
- Small groups with the same cause (object or cell in a register): SET_ALLEGIANCE 9, HUNT 8, TRANSFORM 5, AI disposition 4, FOLLOW 2, GO 2, SET_OTHER 2, GETXY 3.

## Approach
1. Share one resolver for gname[6] (actor copy), gname[1]/[2] (event cell: relative move to the triggering object) and constant-set lnum cells.
2. Apply it to each action in this list.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.

## Result (2026-12-06)
Added `_obj_ref` (fallback to `_static_object_id` and `owner_id`), extended `_static_object_id` to static vars/expressions for `TRANSFORM`, and mapped `GOXY(gname[1], gname[2], who)` after `GETXY` to `MoveToObject` (or order-only for self-GOXY) in `tools/translate/actions.py`. `todo_summary.py`: DS1 **1842 → 1832** sites (-10; `TRANSFORM` 5→1, `GOXY` 23→21, `GETXY` 2→1, `SET_OTHER` 2→1), DS2 **4782 → 4703** sites (-79; `GOXY` 74→32, `SET_OTHER` 29→14, `GETXY` 27→20, `TRANSFORM` 19→16, `HUNT` 12→11, `GO` 3→2, `FOLLOW` 1→0). Added and proved `tests/scenarios/goxy_getxy_cell.json` (`--prove`: main FAIL 0/1, branch PASS 1/1 in 9s); updated `tests/scenarios/ds2_tapestry.json` for first-touch tapestry dialog `S163EA68` (unlocked by `SET_OTHER(gname[7])` on info point 1908); DS1 `harness.py --all` 143/143 (678s), DS2 `--all --ds2` 23/23 (325s).
