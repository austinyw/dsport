---
type: task
title: 'DS1 translation gap: PRINT_NUMBER (23 sites)'
description: 'Dialog text that prints a number from lnum/lbignum/gnum has no mapping.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [gemrb/override/instant.ids, tools/plain/dsrc.py, tools/translate/core.py, tools/translate/dlgbuild.py, tools/translate/bafbuild.py, tools/translate/instances.py, tests/scenarios/print_number.json]
verify: [print_number]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: PRINT_NUMBER

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- `no mapping for PRINT_NUMBER` 23: `PRINT_NUMBER(115, lnum[3])` 10 (G0710001 `71@0x06eb`), `lbignum` 9 (G1570001 `159@0x02a8`), `gnum` 3, `gname` 1.
- IE: a token in the text set with `SetTokenGlobal` from the mirrored variable; see [dialog-switch-print-merge](/tasks/dialog-switch-print-merge.md) for how PRINT_STRING pages are built.

## Approach
1. Map PRINT_NUMBER(x, var) to `SetTokenGlobal` + a token in the page text when var is a mirrored global.
2. Locals: mirror them as the other lnum mappings do.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.

## Result
`todo_summary.py ds1`: 976 -> 954 sites (`no mapping for PRINT_NUMBER` 23 -> 1; only `gname[10]` party gold at `123@0x03f3` remains). Static ints inline directly via `core.print_number`; runtime mirrored variables (`lnum`/`lbignum`/`gnum`/`gbignum`/`lflag`/`gflag`) emit `<VARNAME>` backed by `SetTokenGlobal("VAR","GLOBAL","VAR")` on incoming dialog transitions (`dlgbuild.py`) and before `StartDialogNoSet` (`bafbuild.py`), with `335 SetTokenGlobal` added to `gemrb/override/instant.ids` and `plain/dsrc.immediate` (`IE_DLG_IMMEDIATE`) so tokens update before target state text expands. `dlint.py`: 0 issues; `harness.py --prove print_number`: main FAIL, worktree PASS.
