---
type: task
title: 'DS1 translation gap: BITSNOOP conditions (53 sites)'
description: 'Conditions on BITSNOOP outside the class-mask form that skill-checks.md maps: 121 lines assumed true, 10 bodies skipped.'
status: draft
task_state: done
priority: 4
verify: [bitsnoop_gnum_bit]
size: M
depends_on: []
touches: [tools/translate/core.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: BITSNOOP conditions

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- Group `condition: condition on command BITSNOOP`: 53 sites (36 in regions, 17 only in script dialogs); by script GPL 186 24 lines, 39 18, 179 12, 188 9, MAS114 8.
- Example: G0880001 `GPL 88@0x0b67 IF(2927)`, assumed true.
- Already mapped: `BITSNOOP(obj.71.17, mask)` class tests ([skill-checks](/decisions/skill-checks.md), "Mapping"). The reports do not print the BITSNOOP arguments: print them from the translator or a GPL listing.

## Approach
1. List the BITSNOOP operands (field, mask) per site.
2. Map the flags that have an IE equivalent (state bits; bit tests of a mirrored gflag/gnum as `BitCheck`-style triggers).
3. Record the rest as not expressible with the reason.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.

## Result (agent, 2026-12-10)
- **Operands** (DS1 GPL listings, `extract/ds1/gpl`): `BITSNOOP(gnum/lnum[n], k)` 39 sites (gnum[72] alliance bits 4/8/1/2/16/32 most; gnum[32], [73], [124], [51], lnum[0]); object flag word `obj_special(0x28|0x27).0, 1` 14 (door closed); class `.71.17` 3 (already mapped); `obj_special(0x26).71.35/36/37, 512` 3 and `.17, 512` 1; constant first `BITSNOOP(4|8, gnum[72])` 2 (GPL 189@0x0ba4); computed mask `BITSNOOP(gnum[116..119], lnum[1|3])` 4 (GPL 187).
- **Mapped** (`core.bitsnoop_formula`): BITSNOOP is `(a & b) == b` (DS1 VM handler, see `REG_KEEPING_CALLS` note), so `BITSNOOP(v, k)` on a variable goes through `_bit_test(v & k == k)`: `BitCheck` for one bit, an AND of `BitCheck`s for several, a constant when v is known, a cut when v is STALE. `BITSNOOP(k, v)` (k one bit) is `v` in {0, k}: `Global(v,0) OR Global(v,k)`.
- **Count**: `todo_summary.py ds1` group "condition on command BITSNOOP" 53 -> 15; all sites 1568 -> 1530 (assumed true 548 -> 510). Dialog sources +3% (120.5 MB -> 124.0 MB; G1870250 1.0 -> 2.4 MB, both branches of its gnum[72] tests are now kept).
- **Scenario** `bitsnoop_gnum_bit`: S179C716 with GN072 = 8 reaches s168 (bit 4 clear); `--prove` FAIL on main, PASS here.
- **Not expressible (left)**: 15 sites. `obj_special(0x28).0, 1` after `RANGE(gname[5], NUMTONAME(gnum[59]))` (GPL 74@0x0621/0x0659) and `obj_special(0x27).0, 1` in GPL 114/138 talk handlers: the object is computed or the owner is not a door, so `door_of` finds no door; `obj_special(0x26).71.35-37, 512` (GPL 210, field meaning unknown) and `.17, 512` (GPL 119); a mask from a local the engine computed (`lnum[1]`/`lnum[3]`, GPL 187). Follow-up for the object-flag forms: [gap-bitsnoop-object-flags](/tasks/gap-bitsnoop-object-flags.md).

## Finish

### Finish refusal 1 (2026-12-10)

Reason: REFUSED receipt-missing ds2 REFUSED verify-missing gap-cond-bitsnoop gap-cond-bitsnoop: merge refused (nothing merged), the suite gate (finish-suite-gate): ds2: no suite receipt (D:\Downloads\gemrb\dsport\.claude\worktrees\gap-cond-bitsnoop\build\receipt-ds2.json): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --gate gap-cond-bitsnoop --ds2` in the worktree (after its build), commit, then finish again task gap-cond-bitsnoop has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

### Finish refusal 2 (2026-12-10)

Reason: gate-failed rerun still failed: ds1:psionics_psp_pool

### Resume (2026-12-10)

Refusal 2 was main's own `psionics_psp_pool` regression, fixed on main by [baseline-regression-2026-12-10-1](/tasks/baseline-regression-2026-12-10-1.md); main merged in, gate rerun.

### Finish refusal 3 (2026-12-10)

Reason: gate-failed rerun still failed: ds1:ui_portrait_column

### Resume 2 (2026-12-10)

Refusal 3 was main's own `ui_portrait_column` failure (owned by suite-fix [ui-portrait-column-double-click](/tasks/ui-portrait-column-double-click.md), not in this branch's gate set); main merged in again, gate rerun.

### Finish refusal 4 (2026-12-10)

Reason: gate-failed rerun still failed: ds1:ui_portrait_column

### Resume 3 (2026-12-10)

Main now has the `ui_portrait_column` fix ([ui-portrait-column-double-click](/tasks/ui-portrait-column-double-click.md) done, main 7b98727d); main merged in, gate rerun.
