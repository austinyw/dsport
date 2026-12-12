---
type: task
title: 'DS1 translation gap: lnum = sum of lflags (GPL 70, 12) in dialogs'
description: 'GPL 70@0x0310/0x0321 and 12@0x082e count set lflags into an lnum and test it in the same dialog; the sum is not expressible and the test is assumed true.'
status: draft
task_state: proposed
parent: gap-cond-gnum-leftovers
priority: 5
size: S
depends_on: []
touches: [tools/translate/dlgbuild.py, tools/translate/actions.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# DS1 gap: a sum of local flags

**Opened (agent, 2026-12-11)** from [gap-cond-gnum-leftovers](/tasks/gap-cond-gnum-leftovers.md).

## Sites
- G0700001: GPL 70@0x0310 `SET(lnum[1], lflag[1] + lflag[5] + lflag[6] + lflag[4] + lflag[3])`, 0x0321 `WORD+=(lnum[1], lflag[7] + lflag[2] + lflag[8])`, then 0x0332 `IF(826)` on lnum[1] (assumed true).
- G0120064: GPL 12@0x082e `SET(lnum[0], lflag[15] + lflag[20] + lflag[14] + lflag[33])`, then 0x0842 IF (assumed true).

## Approach
The flags are 0/1, so a count test like `lnum[1] > 0` or `== 8` is a formula over the flags (OR / AND of `Global(flag,1)`), no runtime sum needed: track the value as a sum of variables (a `cases`-style env marker, like `core.known_routine`) and expand the comparison. A runtime chain (`SetGlobal` + `AddGlobals`) would be read stale by the next state's triggers: AddGlobals is no SetGlobal for `dlgbuild.stale_writes`, see [dlg-addglobals-stale](/tasks/dlg-addglobals-stale.md).
