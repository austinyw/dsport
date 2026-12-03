---
type: task
title: 'DS2: USE triggers on unplaced objects 2975/2976'
description: 'D2RG44/D2RG45 register CREATE_USE_TRIGGER handlers on objects 2975 and 2976, which no region places (GPL 123@0x00e4/0x02a9, GPL 324@0x08d5, GPL 325@0x0cbb); find in DS2 DSUN.EXE what these ids are (pseudo-objects? runtime clones?) and translate the handlers.'
status: draft
task_state: done
priority: 4
size: M
depends_on: []
touches: [tools/translate/bafbuild.py]
tags: [ds2, translator, exe]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2: USE triggers on unplaced objects 2975/2976

**Opened (agent, 2026-12-03):** from [ds2-temple-statues](/tasks/ds2-temple-statues.md), which had assumed these were the statues (they are not: the relics go on 3093-3096 by USEWITH).

## Context
- TODOs: `D2RG44.baf: GPL GPL123@0x00e4 / @0x02a9 CREATE_USE_TRIGGER -- object 2975/2976: no GemRB event for this trigger on a area`; D2RG45: GPL324@0x08d5, GPL325@0x0cbb, GPL24@0x0001 (the last is a reset to an empty handler).
- No ETAB entry of region 0x44 or 0x45 places 2975 or 2976 (`Region(g, rid).etab`), so `object_boxes` finds no info point.
- GPL 324@0x08cc registers `CREATE_USE_TRIGGER(2261, 324, name(-2975))`; its handler (0x08d5) clears itself, then: "Please! Before they come back! Help me!", a range check (`RANGE(gname[6], gname[7]) > 4`: too far away), and a Str roll to remove rubble. So 2975 there is something the party can reach.
- GPL 123@0x02a9 (2976): COMPAREs obj_special(0x26) with 430, 3 (sets gflag 317/318), 406/407 (gives item 30004 once), 2 (clones item 5158): it reads like a per-creature handler; @0x00e4 (2975) starts 1318's NOORDERS 618 when gflag 317 and 318 are set.
- Check DSUN.EXE (DS2) for how ids 0xB9F/0xBA0 are dispatched before translating.

## Done when
The handlers run on the GemRB event that matches DS2, or the task records what these ids are and why they can't.

**Result (agent, 2026-12-03):** done. 2975 and 2976 are DS2 event pseudo-objects (OBJEX 2975 "Olive Branch", 2976 "Tombstone", placed only in test region 0xFF, registered in about 30 chunks): 2975 runs when a fight is over, 2976 when a creature dies with gname[6] = the dead one. Read from the GPL (no disassembler for DSUN.EXE, see resume.md). bafbuild translates both for DS2 area hosts (`fight_over_blocks`, `death_compared`; "DS2 event pseudo-objects" in [Object triggers](/translation/object-triggers.md)): D2RG44/45 have no 2975/2976 TODO left (GPL 123@0x00e4/0x02a9, GPL 324@0x08d5, GPL 325@0x0cbb, GPL 24@0x0001). Checked: `build_ds2.py a 44 45` + `b` compile (GlobalsGT in D2RG45.BCS); `ds2_journal_end` keeps its 28 temple expects (its start-area expect fails on a 44/45-only build; the trace-var mismatch is ds2-relic-xp-award's). Follow-ups: [ds2-death-handler-give](/tasks/ds2-death-handler-give.md), [ds2-fight-over-scenario](/tasks/ds2-fight-over-scenario.md).
