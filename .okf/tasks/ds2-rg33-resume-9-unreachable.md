---
type: task
title: 'DS2 D2RG33 init: resume point 9 of PD2RG33 is never entered'
description: 'The D2RG33 area script has 40+ blocks at resume point 9 (the slavers turning hostile, 1002 half-of-map tests), entered only from resume points 2 and 13, which nothing sets. Find why the WHILE/loop entry in MAS 51 / GPL 27 is lost and make the loop reachable.'
status: draft
task_state: proposed
parent: ds2-scenery-exists-rect
priority: 3
size: M
depends_on: []
touches: [tools/translate/bafbuild.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T00:00:00Z
---

# D2RG33: resume point 9 is unreachable

**Opened (agent, 2026-12-18):** from [ds2-scenery-exists-rect](/tasks/ds2-scenery-exists-rect.md). In the built `D2RG33.baf`, resume point 9 of `PD2RG33` ("resume: loop") holds the 1002 box tests (now `Exists(Player1[1824.0.6144.4704])`), the creation of DS166/167/201/205... and the blocks that set the slavers on the party. It is set only by the blocks of resume points 2 (`TODO GPL27@0x003a IF(66)`) and 13, and no block sets `PD2RG33` to 2 or 13, so none of it runs in play (a scenario that forces PD2RG33 = 9 does run it).
**Justification:** a whole stretch of D2RG33's encounter script is dead code; the parent task's 1002 fold can only be shown once it runs.
## Leads
- `grep -n 'SetGlobal("PD2RG33"' work/ds2/merged/baf/D2RG33.baf`: values 2 and 13 are missing; compare with the WHILE handling in `bafbuild` (`resume: loop`) and GPL 27 (`CALL_GLOBAL(@00e4, 27)` at MAS51@0x0009).
## Done when
A scenario entering D2RG33 normally reaches resume point 9 and shows its effect, including the right-half branch of the 1002 test (party at x >= 1824).
