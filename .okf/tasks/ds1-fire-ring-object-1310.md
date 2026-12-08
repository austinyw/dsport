---
type: task
title: 'DS1: does object 1310 (a "Bag" drawn as a fire ring) rest the party?'
description: 'Object 1310 uses the fire ring sprite (OJFF BMP 158, like the Rest icon 1307) but is named "Bag", and is placed 4 times (regions 1C, 1E twice, 29). The port rests only at 1307. Find in DSUN.EXE which objects start a camp, and give 1310 the rest info point if DS1 rests there.'
status: draft
task_state: open
priority: 3
size: S
parent: rest-fire-rings-healing
depends_on: []
touches: [tools/translate/bafbuild.py, tests/scenarios]
tags: [rules, rest, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-08T03:00:00Z
---

# DS1: does object 1310 rest the party?

**Opened (agent, 2026-12-08):** found by [rest-fire-rings-healing](/tasks/rest-fire-rings-healing.md).

## Findings
- `bafbuild.rest_ring_block` gives an `Obj1307_n` rest info point to every placement of object 1307 ("Rest icon"): regions 03 (slave pens) and 1A only.
- Object 1310 draws the same sprite (OJFF +12 BMP 158) and is placed in regions 1C (1), 1E (2) and 29 (1); opends' `world-dump-ds1.md` lists all 4 as item "Bag". It has no USE handler, so the port makes nothing clickable there.
- The cluebook (PDF p14) speaks of fire rings in several areas, so 1310 may be a ring the player can rest at, or a bag that only looks like one.

## Do
- Find DSUN.EXE's camp check (which object or item ids start a rest on USE) and see whether 1310 is one.
- If it is, add 1310 to the rest objects in `bafbuild` (`REST_ICON` becomes a set) and extend `rest_fire_ring` or add a scenario in one of its regions.

## Done when
DS1's rest objects are known from the executable, and every one of them rests the party in the port.
