---
type: task
title: 'DS1 translation gap: SETRECORD of field 67 (2 sites)'
description: 'SETRECORD (obj 89).67 = 1 after CLONE (GPL 147@0x0137) and (obj 1234).67 = 0 on a lock (GPL 137@0x0acc): HP on a creature, unknown on an item record.'
status: draft
task_state: proposed
parent: gap-setrecord-rest
priority: 6
size: S
depends_on: []
touches: [tools/translate/actions.py]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# DS1 gap: SETRECORD of field 67

**Opened (agent, 2026-12-12):** from [gap-setrecord-rest](/tasks/gap-setrecord-rest.md). After it mapped field 74, `tools/todo_summary.py ds1 --top 300` lists 8 `no mapping for SETRECORD` sites: 6 are field 86 ([gap-field86-object-charges](/tasks/gap-field86-object-charges.md)), these 2 are field 67.

## Context
- Field 67 is combat +0, current HP, on a creature (`.okf/reference/ds2-field-map.md`: DS2 13 = DS1 67).
- GPL 147@0x0129..0x0137: `CLONE(name(-89), 1, x, y, 6, 0); SETRECORD obj(89).67 = 1`: the clone starts at 1 HP (a hurt creature that then talks, CREATE_TALKTO_TRIGGER 1077). Candidate: `ChangeStat("DS89",HITPOINTS,1,SET)` / `SetHP`-like action GemRB has; check `kb.py` / gemrb-facts for the action and whether it reaches the clone queued behind it.
- GPL 137@0x0acc: `... snaps the lock. ` then `SETRECORD obj(1234).67 = 0`. Object 1234 is an item record (`extract/ds1/records/item_records.json` line ~2325), so field 67 there is some other item byte (lock state?). Identify it from the GPLX 1 field map before mapping; it may be a door/lock that should open.

## Done when
Both sites translated or documented as no-ops, before/after count from `todo_summary.py ds1 --top 300`, a scenario for the creature form, `harness.py --all` passes.
