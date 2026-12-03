---
type: task
title: 'DS2 translator gaps: triage the 16,623 TODO lines of the DS2 build'
description: 'Group the DS2 build''s work/ds2/src/todo reasons, file one task per gap worth fixing (with a GPL offset each), and fix the cheap ones.'
status: draft
task_state: open
priority: 4
size: M
depends_on: [/tasks/ds2-build-translator.md]
touches: [tools/translate/actions.py, tools/translate/core.py, tools/translate/bafbuild.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 translator gaps

**Opened (agent, 2026-12-03):** from [ds2-build-translator](/tasks/ds2-build-translator.md). The first full DS2 build (`build_ds2.py ab`) left 16,623 TODO lines in `work/ds2/src/todo/todo_rgn*.txt` (DS1: a few hundred). Dialog stats: 172 talk dialogs (34,911 states, 2,615 TODO, 1 too big); script dialogs 1,071 (52,058 states, 9,922 TODO, 1 too big, 3 no text).

Top reasons (count | reason | first example):

| n | reason | example |
|---|---|---|
| 2919 | assignment not expressible | G0330001 GPL 33@0x17d2 `SET(lnum[0], gnum[40])` |
| 2388 | condition: comparison | G0330001 GPL 33@0x17e2 `IF(6122)` |
| 1456 | condition: field comparison | G0330001 GPL 33@0x0010 `IF(22)` |
| 683 | RANGE between objects the owner is not one of | D2RG010D.baf GPL30@0x11b9 |
| 636 | lnum holds an engine-computed value; assumed true | G0400001 GPL 40@0x0018 |
| 515 | TELEPORT to another region | D2RG01.baf GPL48@0x0139 `TELEPORT(name(-133), 255, 20, 20, 1)` (own task: [ds2-teleport-regions](/tasks/ds2-teleport-regions.md)) |
| 2300+ | unknown REQUEST 29/30/33/34/37/38/44/49/52 | own task: [ds2-request-codes](/tasks/ds2-request-codes.md) |
| 449 | FIGHT mapped to Enemy() | G0510001 GPL 51@0x0365 |
| 343 | no mapping for PRINT_NUMBER | G0330001 GPL 27@0x00ba |
| 209 | CLEAR_LOS of a computed object | G0510001 GPL 51@0x22c7 |
| 176 | xp award not static | G0330001 GPL 27@0x0089 |
| 171 | condition on STRING_COMPARE | G2950103 GPL 295@0x0274 |

`build/todosum.py`-style grouping: strip numbers from the reason after ` -- `, count, keep the first `<dialog> GPL <chunk>@<off>`.

## Do
- Read DS2's GPL at the offsets (`gpl_disasm`, [ds2-gpl-disassembly](/tasks/ds2-gpl-disassembly.md)); compare the reason counts with DS1's to see which are DS2-only (global scripts 27/33/51 dominate).
- File one task per gap worth fixing; fix the cheap ones here with a scenario each.

## Done when
Every reason over 100 lines has a task or a note on why it stays a TODO.
