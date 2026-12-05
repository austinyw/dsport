---
type: task
title: 'DS2: clicking door 2974 after the wards are off (GPL 137@0x02e1)'
description: 'The LOOK/USE half of GPL 137@0x0001 (COMPARE(obj_special(0x27).0) == door 2974 -> CALL_LOCAL @0x02e1: SET_OTHER(gname[7]), all four field-7 ward bits set -> the stairs prompt @0x050e) is not wired: D2RG32.baf sets TK2974 but no script or dialog reads it.'
status: draft
task_state: proposed
parent: ds2-ward-door-stairs
priority: 4
size: S
depends_on: [/tasks/ds2-ward-door-stairs.md]
touches: [tools/translate/bafbuild.py, tests/scenarios]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS2: clicking door 2974 after the wards are off (GPL 137@0x02e1)

**Opened (agent, 2026-12-04):** from [ds2-ward-door-stairs](/tasks/ds2-ward-door-stairs.md). Today the stairs prompt S13756C4 ("Do you go down the stairs?") opens only from the USEWITH handler 4 with all four ward bits set (`F7_2974` = 15). In DS, clicking the door afterwards (`@0x02e1`, `(obj_special(0x2c).7 & 15) == 15`) asks again; otherwise it checks REQUEST(24, ...) and the door state.

- `TK2974` is armed in `D2RG32.baf` (arm bit 4096) but never tested: find why door 2974's LOOK handler has no click block (door vs info point host; see [Object triggers](/translation/object-triggers.md)).

## Done when
Clicking door 2974 with `F7_2974` = 15 opens the stairs prompt, and a scenario shows it.
