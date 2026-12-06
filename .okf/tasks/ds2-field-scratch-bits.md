---
type: task
title: 'DS2 fields 19, 25 and 33 as script scratch bits'
description: 'DS2 scripts set fields 25 and 33 (combat +0x18 / +0x20; kind 5 objects +0x15 / +0x16) by REQUEST 49 and by assignment, and read the bits back (obj.25 & 2); mirror them in per-object globals as field 7 is (core.F_DS2_FIELD7).'
status: draft
task_state: proposed
parent: ds2-request-codes-rest
priority: 5
size: M
depends_on: []
touches: [tools/translate/core.py, tools/translate/actions.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS2 fields 19, 25 and 33 as script scratch bits

**Opened (agent, 2026-12-06):** from [ds2-request-codes-rest](/tasks/ds2-request-codes-rest.md). The DS2 todo reports have SET_FIELD 25 (171 lines) and 33 (33 lines), mostly with computed values (`lnum[0]`). The scripts also write these fields directly (`obj_special(0x27).25 = obj_special(0x27).25 | ...`, 39 sites) and test their bits (`obj.25 & 1`, `& 2`; `obj.33 & 128`). Field 19 (+0xF, 212 lines) is set to 17 on freshly CLONEd monsters (`obj_special(0x28)`) and read back once.

## Leads
- Field 7 already works this way: `core.F_DS2_FIELD7`, `field7_var`, `field7_set_actions`, `bit_set_actions`, and REQUEST 49 field 7 (`actions.F49_FIELD7`). Generalise them to a set of DS2 scratch fields (globals `F25_<oid>`, `F33_<oid>`).
- Before treating +0x18 as pure scratch, check whether the engine reads it (the opends combat block says flags 0/0x20): grep the exe for `[es:bx+0x18]` after `imul ax,ax,0x31; les bx,[0x19c9]`.

## Done when
Fields 25 and 33, set by REQUEST 49 or by assignment, are mirrored and read back, with a scenario.
