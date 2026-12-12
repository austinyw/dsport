---
type: task
title: 'DS2 build: custom chargen creates DS2-level characters (7 single, 6 per class)'
description: 'The shared darksun chargen (DSCharGen.py) creates DS1 characters (STARTXP: level 3 single-class, 2 per class multi). A DS2-created character starts at level 7 single-class, 6 per class multi-class. Make the DS2 game''s chargen do that, keeping DS1''s unchanged.'
status: draft
task_state: in-progress
priority: 6
size: M
depends_on: [/tasks/ds2-new-game-party.md]
touches: [gemrb/GUIScripts/darksun, tools/rules.py, tools/build_game.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: custom chargen at DS2 levels

**Opened (agent, 2026-12-03):** follow-up of [ds2-new-game-party](/tasks/ds2-new-game-party.md), which gave the DS2 game DS2's own pre-made roster but left custom chargen alone.

Evidence (DS2 saves under the install's `cloud_saves`): characters created in DS2 (names from RESOURCE.GFF `TEXT` random-name lists) start at level 7 single-class and 6 in each class multi-class (6/6/6 triple), like the roster in [Dark Sun data formats](/reference/dark-sun-data-formats.md). The DS1 rule is CLSKILLS `STARTXP` shared by the classes.

## Do
- Find how DSCharGen.py sets the new character's XP/levels, and give the DS2 game DS2's starting levels: a table only the DS2 build writes (as `parties_ds2.txt` is chosen by `lay.name` in `compile_game`), or a DS2 `STARTXP` that yields them. DS2's levels do not follow an even XP split (Zontorra ranger/thief 6/6 at 36000), so a per-class level column may be simpler than XP.
- Proficiency slots, thief points, spells and psionic powers follow the higher level.

## Done when
A DS2 custom character comes out at 7 / 6-per-class, and `custom_party_chargen` (DS1) still passes.
