---
type: task
title: 'DS2 build: DS2''s new-game party (import a DS1 party or make one)'
description: 'A DS2 new game starts with DS1''s pregen parties (gemrb/pregens/parties.txt) through the shared darksun GUIScripts. Find what DS2 itself offers (CHARSAVE.GFF pre-made party, CHARTRAN import of a DS1 party, chargen at DS2 levels) and give the DS2 game that start.'
status: draft
task_state: done
priority: 5
size: M
depends_on: []
touches: [tools/pregens.py, tools/build_game.py, gemrb/GUIScripts/darksun]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: DS2's new-game party

**Opened (agent, 2026-12-03):** split from [ds2-start-new-game](/tasks/ds2-start-new-game.md).

**Result (agent, 2026-12-03):** done. DS2 ships no pre-made PC party file, but its shipped `CHARSAVE.GFF` holds a ten-character level 6-7 roster (CHAR ids 34-43) next to the joinable NPCs. `gemrb/pregens/parties_ds2.txt` groups that roster into three parties: Borzak's Band, Gerakis' Company and The Thri-Kreen Clutch. Race, sex, alignment, abilities, classes, levels and XP come from the records. `compile_game` picks the file when `lay.name == 'ds2'`. `pregens.py` takes a member's `levels` and `xp` as given and allows any number of parties. DS1 is unchanged: `parties.txt` gives the same 20 pregens, and the `pregen_party` scenario plus all 121 DS1 scenarios pass. `ds2_new_game` now also checks that Player1 is Borzak at level 7 with 75000 XP. CHARTRAN import and DS2-level custom chargen were not done: see the follow-ups [ds2-import-ds1-party](/tasks/ds2-import-ds1-party.md) and [ds2-chargen-levels](/tasks/ds2-chargen-levels.md). The fields that are still the port's picks (portraits, powers, profs, grouping) are in [ds2-roster-fidelity](/tasks/ds2-roster-fidelity.md). The record layout is in [Dark Sun data formats](/reference/dark-sun-data-formats.md).

Today `compile_game` writes DS1's five pregen parties into both games, and the DS2 game uses the same GameType `darksun` and the same Start.py / SetupGame.py, so a DS2 new game offers DS1's parties at DS1 levels. That is a stand-in.

## Do
- Find DS2's own new-game party: the install's `CHARSAVE.GFF` (a pre-made party?), `CHARTRAN.EXE` (DS1 party import), and the levels a new DS2 character starts at.
- Decide how the GUIScripts tell DS2 from DS1 if they must differ (a `game.yaml` / cfg flag read by Start.py, or a 2DA only the DS2 build writes, such as its own `dsparty.2da`), keeping DS1 unchanged.

## Done when
A DS2 new game starts with DS2's party (pre-made or imported), and the DS1 start is unchanged (DS1 party scenarios pass).
