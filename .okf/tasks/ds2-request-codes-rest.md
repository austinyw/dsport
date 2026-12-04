---
type: task
title: 'DS2 REQUEST codes 22-28, 36, 40, 46, 47, 51, 53 and SET_FIELD 7/19/25/33'
description: 'The DS2 build still reports unnamed REQUEST codes (46: 232 lines, 27: 115, 47: 75, 25: 56, 26: 51, ...) and REQUEST 49 fields without a mapping; name each from DSUN.EXE overlay 35 and translate what GemRB can do.'
status: draft
task_state: open
priority: 5
size: M
depends_on: []
touches: [tools/translate/actions.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 REQUEST codes, the rest

**Opened (agent, 2026-12-03):** from [ds2-request-codes](/tasks/ds2-request-codes.md), which named and mapped 29/30/33/34/37/38/44/49/50/52 ([DS2 REQUEST codes](/reference/ds2-request-codes.md)). The DS2 build's todo reports (2026-12-03) still have: REQUEST 46 (232 lines), 27 (115), 47 (75), 25 (56), 26 (51), 23 (19), 28 (16), 36 (15), 51 (11), 22 (6), 40 (4), 53 (1); and SET_FIELD 19 (212), 25 (171, the script flags byte, combat +0x18), 7 (43), 33 (33).

## Leads (overlay 35 arms, `tools/x86dis16.py --ds2-request N`)
- 25: byte 0x308:[6] = a. 26 / 27: near calls 0x1B9F / 0x1F06 with (a, b). 28: words 0x370:[0x36] = a, [0x34] = b.
- 46: arm 0x25E; 47: arm 0x20B stores cells a, b (x*1000+y) as pixel centres in [43D1..43D5]; 48: arm 0x1DA.
- 36: far call to resident 0x21929 (the view module); 51: cursor-mode query (with 15). 22-24, 40, 41: per-match callbacks ovr35+0x1B7A / 0x2057 / 0x2029 / 0x2085 / 0x214E.
- SET_FIELD 25: if scripts only read the bits back (`obj.25 & n`), mirror it in a variable as other fields are (core.field_formula).

## Done when
Each of these codes has a name in `actions.DS2_REQ` and a row in the reference, and the ones GemRB can do are translated with a scenario.
