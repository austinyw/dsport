---
type: task
title: 'DS1 translation gap: GIVE of a computed item or to a computed object (70 sites)'
description: 'GIVE(n, gname[7], obj, 9999) creates the used item (33), GIVE(n, obj, gname[7], 9999) gives to the handler object (31), GIVE of NUMTONAME(lnum) (6).'
status: draft
task_state: open
priority: 4
size: M
depends_on: []
touches: [tools/translate/actions.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: GIVE with computed operands

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- `GIVE of a computed item/count` 39: `GIVE(2, gname[7], name(-1070), 9999)` 33 (rgn0B G1850001 `185@0x0026`), `ACCUM(GIVE(1, NUMTONAME(lnum[0]), gname[5], 9999) == 0)` 6 (rgn28 info point 1370 `GPL124@0x055a`).
- `GIVE to a computed object` 31: `GIVE(1, name(-1384), gname[7], 9999)` (rgn05 info point 2266 `GPL86@0x00a3`).
- gname[7] in a USEWITH/handler is the registration's first object (object-triggers.md, "USEWITH"); GIVE semantics: dark-sun-data-formats.md, "Items (DS1)".

## Approach
1. Resolve gname[7] per handler registration (known object per copy) for both forms.
2. NUMTONAME(lnum): expand when lnum takes few constant values.
3. Map to `GiveItemCreate`/`CreateItem` on the resolved object.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.
