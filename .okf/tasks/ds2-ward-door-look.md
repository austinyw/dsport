---
type: task
title: 'DS2: clicking door 2974 after the wards are off (GPL 137@0x02e1)'
description: 'The LOOK/USE half of GPL 137@0x0001 (COMPARE(obj_special(0x27).0) == door 2974 -> CALL_LOCAL @0x02e1: SET_OTHER(gname[7]), all four field-7 ward bits set -> the stairs prompt @0x050e) is not wired: D2RG32.baf sets TK2974 but no script or dialog reads it.'
status: draft
task_state: done
parent: ds2-ward-door-stairs
priority: 4
size: S
depends_on: [/tasks/ds2-ward-door-stairs.md]
touches: [tools/translate/bafbuild.py, tests/scenarios]
tags: [ds2, translator]
verify: [ds2_ward_door]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS2: clicking door 2974 after the wards are off (GPL 137@0x02e1)

**Opened (agent, 2026-12-04):** from [ds2-ward-door-stairs](/tasks/ds2-ward-door-stairs.md). Today the stairs prompt S13756C4 ("Do you go down the stairs?") opens only from the USEWITH handler 4 with all four ward bits set (`F7_2974` = 15). In DS, clicking the door afterwards (`@0x02e1`, `(obj_special(0x2c).7 & 15) == 15`) asks again; otherwise it checks REQUEST(24, ...) and the door state.

- `TK2974` is armed in `D2RG32.baf` (arm bit 4096) but never tested: find why door 2974's LOOK handler has no click block (door vs info point host; see [Object triggers](/translation/object-triggers.md)).

## Done when
Clicking door 2974 with `F7_2974` = 15 opens the stairs prompt, and a scenario shows it.

## Result (agent, 2026-12-10)
Already fixed by [ds2-usewith-multi-item](/tasks/ds2-usewith-multi-item.md) (b9ba714b, 2026-12-06); no code change here. The cause was the host: door 2974 is not placed in D2RG32, so its LOOK handler had no click box. Since b9ba714b, the TRANSFORM of tapestry 2973 into the door (`actions._transform_clicked`, `ctx.click_host[2974] = 2973`) makes 2974's click handlers share the tapestry's info point `Obj2973_0` (`D2RG3212`). Main's DS2 build (f803970a) now has `// CREATE_LOOK_TRIGGER handler 1 of object 2974: GPL 137@0x0001` in `D2RG3212.baf`. Its block guarded by `Global("TK2974",1)`, `Global("UW2974",-1)` and the four `BitCheck("F7_2974",1/2/4/8)` opens `S13739D1`, the @0x050e stairs prompt. The same dialog's s0 is @8970, as in S13756C4. The other blocks cover the wards-on case, with one TODO left: GPL137@0x0308, the REQUEST condition. The final steps of `tests/scenarios/ds2_ward_door.json` click the door with `F7_2974` = 15, choose `[Use/Look]` in W2974, reach `S13739D1`, and "Yes" goes to D2RG43. That covers the "Done when" line.

Evidence (2026-12-10, worktree DS2 build): `harness.py ds2_ward_door --ds2` exited 0. Every expect passed, and the log shows `[S13739D1 s0] The stench of death and decay assaults you as you peer down the steps.  Do you go down the stairs?` and then "with the wards off, looking at the door and 'Yes' takes the party down to D2RG43".
