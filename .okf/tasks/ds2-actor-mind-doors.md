---
type: task
title: 'DS2 build: actor AI mind and door ids for DS2 objects'
description: 'DS2 creatures all get mind 2 (DSCOMBAT) because no DS2 mind byte is known, and actors/doors use DS1 door id ranges on DS2 objects. Find both in the DS2 data.'
status: draft
task_state: done
priority: 4
size: M
depends_on: []
touches: [tools/vendor/ds1_parsers.py, tools/doors.py, tools/actors.py, .okf/reference/dark-sun-data-formats.md]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: actor AI mind and door ids for DS2 objects

**Opened (agent, 2026-12-03):** follow-up of [ds2-build-actors](/tasks/ds2-build-actors.md).

## Found
- DS1's combat record +30 is the "mind" byte that `translate.actions.mind_script` turns into the CRE's default script (1 DSFLEE, 8 none, else DSCOMBAT). The DS2 combat block (ref/opends `object-formats.md` 2.2) has no known equivalent, so `ds1_parsers.parse_ds2_monsters` writes `mind: 2` for every DS2 creature and every DS2 actor runs DSCOMBAT, villagers included. Candidates: the +16 "data remnant" word (0 in 336/352), or the allegiance byte +21 (0 party, 4 friendly, 7 hostile, 1 placed-neutral, 5 mercenaries).
- `doors.is_door` checks DS1 id ranges (0x46A..0x49C, 0x803..0x898). `rgn2area.convert` (`doors.region_doors`) and `ActorBuilder.candidates` (the invisible door leaves) use it for DS2 objects too. DS2 objects in those ranges are treated as door leaves, and real DS2 doors are not.

## Do
- Find what drives a DS2 creature's AI (DS2 EXE) and map it to the CRE's default script; fill `mind` from it.
- Find DS2's door object ids (OJFF/scmd or the DS2 GPL door toggles) and make `doors.is_door` take the game.

## Done when
DS2 friendly creatures don't run DSCOMBAT, and DS2 doors are built from DS2 door ids; DS1 builds are unchanged.

## Result (agent, 2026-12-03)
**Result:** DS2 doors come from DS2's own door range (2400-2949, DS2 EXE 0x6944E) with DS2's state byte (+0x10) and BMP frames. DS2 has no mind byte, so every DS2 creature keeps DSCOMBAT, and its allegiance decides whether it fights.
- Mind: DS2's field map (OBJEX FNFO 1) assigns a field to every combat-block byte and none is a disposition. The +16 word is the PC template number (1-13 on the 18 party/joinable rows), not a mind, and no DS2 script writes an AI field. Keeping DSCOMBAT for all matches DS2: the AI acts by allegiance, and DSCOMBAT only attacks `NearestEnemyOf`, so a friendly or neutral creature (EA 0x80, the CRE default) does nothing. The "don't run DSCOMBAT" wording is met in behaviour, not by an empty slot. An empty slot would break hostile-later civilians (allegiance 1; DS2 scripts set 7 on 465 sites). Wrong EAs for DS2's allegiance enum are filed as [ds2-allegiance-ea](/tasks/ds2-allegiance-ea.md). `parse_ds2_monsters`' docstring and the data-formats concept record this.
- Doors: `doors.is_door(game, oid)`; DS2 = 0x960-0xB85. `doors.records(game)` loads DS2's item_records.json and reads the state from `mirror` (+0x10, EXE 0x691EA vs DS1 0x6290D; bits as DS1, 0x69700). `_frames` takes BMP frame 0 / last for SCMD-less DS2 doors. `doors.py --list --game <DS2>` lists 54 doors with distinct closed/open frames. `build_ds2.py a 3D 43` builds 6 + 1 ARE doors (D2RG43 DR2505: locked, lock 100, distinct open/closed polygons). Before this, DS2 used DS1 ids (1 object in range) and DS1 records.
- DS1 unchanged: `doors.py --list` output is byte-identical to main's (226 doors). The DS1 paths only gained the `game` argument. No harness run: no DS1 output changes, and the DS2 game has no harness yet ([ds2-build-stamp](/tasks/ds2-build-stamp.md)). In-game frame check filed as [ds2-door-frames](/tasks/ds2-door-frames.md).
