---
type: task
title: 'DS2 build: custom chargen creates DS2-level characters (7 single, 6 per class)'
description: 'The shared darksun chargen (DSCharGen.py) creates DS1 characters (STARTXP: level 3 single-class, 2 per class multi). A DS2-created character starts at level 7 single-class, 6 per class multi-class. Make the DS2 game''s chargen do that, keeping DS1''s unchanged.'
status: draft
task_state: done
verify: [ds2_chargen_levels, custom_party_chargen, chargen_rules, rule_tables, ds2_levelup_party]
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

## Result
Done (2026-12-12). `tools/rules.py` writes a clskills.2da `STARTLEV` column: `DS2_START_LEVELS` (7 single, 6 per class multi) in the DS2 build, 0 in DS1 (derive from STARTXP as before). DS2 STARTXP: a single class its level-7 threshold (fighter 64000, cleric 55000 = roster Terrannus); a multi n x the highest member's level-6 threshold, held below the cheapest member's level 7 (F/M/T 119997), so no class levels up at once. `DSCharGenRules.GetStartingXPAndLevels` returns the fixed levels, so proficiency slots, thief points, spell slots, HP, THAC0 and PSPs follow them; `GetPsionicRules` gives a DS2 psionicist 3 + 1 per psionicist level above 2 (7 at level 6, 8 at 7; the level-up pick rule). New scenario `ds2_chargen_levels` (DS2) PASS: gladiator 7 at 64000 XP, THAC0 14; Thri-Kreen F/Psi 6/6, THAC0 15, 7 powers. DS1 `custom_party_chargen`, `chargen_rules`, `rule_tables`, `chargen_abilities_skills` and DS2 `ds2_levelup_party` PASS. Doc: character-rules.md "DS2 start levels".
