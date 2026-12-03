---
type: task
title: 'DS2 build: map the DS2 allegiance enum to the IE EA'
description: 'translate.actions.allegiance_ea reads DS1 allegiance bits (1 party side, 2 hostile). DS2 has a 12-value enum (0 party, 1 placed-neutral, 4 friendly, 5 mercenaries, 7 hostile, ...), so DS2 SET_ALLEGIANCE(x, 1) would make civilians ALLY and 6 (a party-side ally) ENEMY.'
status: draft
task_state: done
priority: 4
size: S
depends_on: [/tasks/ds2-build-translator.md]
touches: [tools/translate/actions.py, tools/actors.py, tools/translate/driver.py, tools/build_game.py, tools/build_ds2.py, tests/scenarios/ds2_allegiance.json]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: map the DS2 allegiance enum to the IE EA

**Result (2026-12-03):** `allegiance_ea(a, ctx.game)` maps DS2 {0,4,5,6} to ALLY, 7..11 to ENEMY, 1/2/3 to NEUTRAL; DS2 CREs take their EA from the record (`ActorBuilder(ea_from_records=True)`); DS2 scripts never read the allegiance field. Scenario `ds2_allegiance` (D2RG3E: drakes fight, the elementals and Prosser, set to 1 by the area script, stay NEUTRAL). Also fixed the DS2 Stage A crash in `translate_game`'s `pc_figures()` on DS2's OBJEX (DS2 only writes DS1's figures now). Follow-ups: [ds2-gpl-field-map](/tasks/ds2-gpl-field-map.md), [ds2-faction-infighting](/tasks/ds2-faction-infighting.md). Details: [Allegiance and hostility](/gameplay/allegiance-hostility.md).

**Opened (agent, 2026-12-03):** follow-up of [ds2-actor-mind-doors](/tasks/ds2-actor-mind-doors.md).

## Found
- DS2 has no mind byte (ds2-actor-mind-doors): a DS2 creature's side is only its allegiance (combat +21), and
  DSCOMBAT acts on the EA. So the DS2 EA mapping decides who fights.
- `actions.allegiance_ea` uses DS1's bits: `a & 2` -> 255, `a & 1` -> 4 (ALLY), else 128. On the DS2 enum
  (ref/opends `object-formats.md` 2.2 and 2.6) that gives 1 (placed-neutral civilians, 91 creatures, 76 script
  sets) -> ALLY, 3 and 6 -> ENEMY (6 is a party-side ally), 5 (mercenaries) -> ALLY, 0 (party) -> NEUTRAL.
- DS2 scripts: REQUEST(18, x, a) sets a = 7 (465), 1 (76), 8 (38), 4 (18), 9 (18), 10 (14), 3 (7), 11 (4), 2 (3), 6 (3).
- DS2's hostility matrix (DS2 EXE 0x237dd): {0,4,5,6} hostile to {7..11}; {2,7,8} hostile to {3,4,6,8,9,10,11};
  {3,9,10} hostile to {2,5,6,8,11}; 1 hostile to nobody. IE EA has only ally/neutral/enemy, so 8..11 and 2/3
  (monster infighting factions) need a decision on what to collapse.
- Every CRE is built with EA 0x80 (make_cre default); DS1 relies on scripts. A DS2 creature placed with
  allegiance 7 may need EA ENEMY in the CRE or ARE actor if no script sets it.

## Do
- Make `allegiance_ea` game-aware (DS2: 0/4/5/6 -> ALLY or GOODCUTOFF side, 1 -> NEUTRAL, 7..11 -> ENEMY;
  decide 2/3) and use it for DS2 SET_ALLEGIANCE and the `obj.23` field read.
- Check whether placed DS2 hostiles need their EA set at build time.

## Done when
A DS2 civilian set to allegiance 1 stays neutral and an allegiance-7 creature fights the party (harness scenario).
