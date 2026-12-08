---
type: task
title: 'DS1: does object 1310 (a "Bag" drawn as a fire ring) rest the party?'
description: 'Object 1310 uses the fire ring sprite (OJFF BMP 158, like the Rest icon 1307) but is named "Bag", and is placed 4 times (regions 1C, 1E twice, 29). The port rests only at 1307. Find in DSUN.EXE which objects start a camp, and give 1310 the rest info point if DS1 rests there.'
status: draft
task_state: done
verify: [rest_fire_ring_1310, rest_fire_ring]
priority: 3
size: S
parent: rest-fire-rings-healing
depends_on: []
touches: [tools/translate/bafbuild.py, tests/scenarios, .okf/decisions/ds-vs-gemrb.md]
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

## Result (2026-12-08)
Yes, 1310 rests the party. DSUN.EXE's object-use routine (overlay segment 15, entry at file 0x62b86, resolved with opends `ovr-map.py`; `ndisasm -b16`) compares the used object's id (`[si+0x1a]`) with 0x51b (1307) and 0x51e (1310), and for either calls far `0x5e8:0x20`. That is segment 38 entry 0 (file 0x8066d), DS1's rest routine: with a combat flag set it prints `ds:0x2524` "NO RESTING DURING COMBAT", otherwise `ds:0x253d` "THE PARTY RESTS" (DGROUP base = file 0x48960: the two strings are 0x19 apart at file 0x4ae84/0x4ae9d). No other object id is checked there, and DSUN.EXE has no other comparisons with those two immediates. `bafbuild.REST_OBJECTS` = (1307, 1310): every placement gets an `Obj<id>_n` info point (4 new ones: 1C, 1E twice, 29), resting out of combat (`CombatCounter(0)`) and saying "No resting during combat." in combat (that branch is not covered by a scenario). Scenario `rest_fire_ring_1310` (D1RG1E): a click on the ring rests (8 hours pass, Player1 1 -> 22 HP); `rest_fire_ring` (1307) still passes.