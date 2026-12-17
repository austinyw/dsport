---
type: task
title: 'DS1 Gerakis AC 8: find the -1 over base 10 less DEX 15'
description: 'DSUN.EXE compute_AC gives Gerakis base 10 (+0x27) + DEX 15 (-1) = 9, but capture 009/013 shows 8; parties.txt keeps ac 9 to match. Find the missing -1 (a worn item, the gladiator term, an effect).'
status: draft
task_state: done
parent: ds1-pc-record-ac-dex
priority: 8
size: S
touches: [gemrb/pregens/parties.txt]
verify: [ds1_default_party]
tags: [ds1, combat, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# DS1 Gerakis AC: the missing -1

**Opened (agent, 2026-12-11):** found by [ds1-pc-record-ac-dex](/tasks/ds1-pc-record-ac-dex.md).

## Finding
DSUN.EXE's compute_AC (ovr5 file 0x58dd3, also the VIEW CHARACTER AC: display sites push flag 0 at e.g. 0x638ca) is: character record +0x27, plus each worn item whose base type (`[0x1669]` stride 0x14) has flag 0x80 at +0xf (its instance bonus +0x14 and base AC +0x12), less `level in class 10 / 5` when the class mask +0x12 has bit 0x40 (gladiator), plus ovr32 0x7c557 (DEX AC table for every class unless the caller's flag is set; caps and terms from the active spell-effect bitset). This fits Cermak (10 - 4 = 6), K'Ratchek (5 - 5 = 0) and Cilla (10 - 5 - 1 armor = 4). Gerakis (+0x27 = 10, DEX 15, gladiator 3: 3 / 5 = 0) gives 9, while captures 009 and 013 show 8. His combat record's stored AC byte is 9 as well, so the -1 comes from play time. Capture 009 shows him with an item in the left column's 2nd slot (Cermak's sling slot), the long sword below it and the club in the right column's 3rd slot. parties.txt keeps `ac: 9` so the port shows 8.

## Do
- Identify Gerakis's items in capture 009 (left column 2nd slot, right column 3rd slot) and whether either base type has flag 0x80 (an AC piece), or whether an effect bit is set at game start (0x598:0x25 bitset: [bp-0xe] bit 0x10 = effect 4 gives -1).
- Give parties.txt the base 10 plus the item or effect that makes the -1, or record why 9 stays.

## Justification
Only DS1 party member whose AC the engine rule does not yet explain; the port matches the capture today through a hand-set base.

**Result (agent, 2026-12-12):** the -1 is a worn **Arm Armor** (record 1023, IT1R base type 7: Arms, base AC 1, flag 0x80), no effect bit. Its 14x13 world sprite (OJFF bmp 2391, frame 0) matches capture 009's left column 2nd slot (the arms slot; its empty icon is a bracer) on all 58 opaque pixels at (59,64); Ring/Brigandine Arm Armor match 1 and 5 pixels. So Gerakis = base 10 - 1 armor - 1 DEX 15 = 8, the same rule as Cilla. parties.txt: `ac: 10`, items + `["DI01023", 3]` (gloves word, as actors.PLACEMENT_SLOT gives placement 3); scenario `ds1_default_party` expects the piece in GUI slot 4 and still AC 8 0 6 4 (PASS 14/14). character-rules.md "Pre-generated parties" updated.
