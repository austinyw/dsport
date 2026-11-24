---
type: tool
title: "Dialog verification tools"
description: "dlgdiff.py semantic DLG comparison and dlint.py stale-read linter."
status: draft
tags: [dialog, verification, lint]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-cdefbc4c26f72646f66298e615b08122996bfce6
    resource: git:cdefbc4c26f72646f66298e615b08122996bfce6
    last_modified: 2026-11-23T18:40:13Z
  - id: git-5d916e75809e63a942dc104bab36cdd7ab36e68f
    resource: git:5d916e75809e63a942dc104bab36cdd7ab36e68f
    last_modified: 2026-11-23T18:56:35Z
---

# Dialog verification tools

- `tools/plain/dlgdiff.py` compares two DLG sets state by state, resolving strrefs through each side's TLK, so a refactor can be checked without byte comparison. It reported the staged pipeline equivalent on 125 of 125 dialogs.
- `tools/plain/dlint.py` lints `.d` sources for stale reads (a transition's SetGlobal variable read by the target state's triggers) and dead-end risk; see [Dialog evaluation order](/engine/dialog-evaluation-order.md). Stale reads fell from 4694 to 18 after pending writes were kept.
