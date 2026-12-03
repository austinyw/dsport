---
type: task
title: 'DS2 build: actor AI mind and door ids for DS2 objects'
description: 'DS2 creatures all get mind 2 (DSCOMBAT) because no DS2 mind byte is known, and actors/doors use DS1 door id ranges on DS2 objects. Find both in the DS2 data.'
status: draft
task_state: open
priority: 4
size: M
depends_on: []
touches: [tools/vendor/ds1_parsers.py, tools/doors.py, tools/actors.py]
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
