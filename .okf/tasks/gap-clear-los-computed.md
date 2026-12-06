---
type: task
title: 'DS1 translation gap: CLEAR_LOS of a computed object (26 sites)'
description: '`CLEAR_LOS(gname[6])` resets a line-of-sight trigger of the handler actor.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [tools/translate/actions.py, tests/scenarios/clear_los_computed.json]
verify: [clear_los_computed]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: CLEAR_LOS(gname[6])

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- `CLEAR_LOS of a computed object` 26, all `CLEAR_LOS(gname[6])` (G20809E0 `208@0x09e0`; 15 only in script dialogs, S08099EE `80@0x0860`).
- Pairs with [gap-trigger-computed-handler](/tasks/gap-trigger-computed-handler.md): same register, same handler kinds.

## Approach
1. Resolve gname[6] per actor copy as in gap-trigger-computed-handler.
2. Map to resetting that actor's LOS registration variable.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.

## Result (2026-12-06)
Extended `owner_id()` in `tools/translate/actions.py` to resolve `gname[6]`/`gname[7]` from `C.GNAME_OBJECT` (`"DS<oid>"`/`"TN<oid>"` in script dialogs) and single-speaker `C.DIALOG_SPEAKERS` (in talk dialogs). `todo_summary.py`: DS1 **1895 → 1842** sites (-53; `CLEAR_LOS of a computed object` **26 → 6**; remaining 6 are area/region scripts and multi-speaker dialogs), DS2 **4878 → 4782** sites (-96; `CLEAR_LOS of a computed object` **22 → 7**). Added and proved `tests/scenarios/clear_los_computed.json` (`--prove`: main FAIL 0/1, branch PASS 1/1 in 9s); DS1 `harness.py --all` 142/142 (688s), DS2 `--all --ds2` 23/23 (407s + 190s rerun of `ds2_death_give`).
