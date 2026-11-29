---
type: task
title: 'Chargen screens: abilities, proficiencies and thief skills'
description: 'Implement DS1 ability rolling (best of 4 x 4d4+4 + racial mod) with BG2 redistribution, weapon proficiency selection, and thief skill point allocation.'
status: draft
task_state: done
priority: 3
size: M
depends_on: [/tasks/chargen-race-class.md]
touches: [gemrb/GUIScripts/darksun/DSCharGen.py, gemrb/GUIScripts/darksun/DSCharGenScreens.py, tests/scenarios/chargen_abilities_skills.json]
tags: [chargen, ui, rules]
generated:
  by: antigravity/gemini
  at: 2026-11-28T22:05:00Z
---

# Chargen screens: abilities, proficiencies and thief skills

## Goal
Implement the Abilities, Weapon Proficiencies, and Thief Skills subscreens in `DSCharGen`, using DS1's stat-rolling rule and BG2-style point allocation from the native 2DAs.

**Result (2026-11-29):** Added Abilities (DS1 best of 4 x 4d4+4 + racial mod, `+`/`-` pool, Total Roll, Reroll/Store/Recall), Weapon Proficiencies (`weapprof`/`profs`/`profsmax` caps for starting levels, Reset), and Thief Skills (`skills.2da` points in steps of 5 with `skillrac`/`skilldex` bonus preview, Reset) on `guicg.chu` `WIN_ALLOC` in `DSCharGenScreens.py`, updated `HubQuickFillPressed` in `DSCharGen.py` to preserve valid chosen stats/proficiencies/skills, and added `tests/scenarios/chargen_abilities_skills.json` (all 3 screenshots verified; `chargen_abilities_skills`, `chargen_race_class`, `chargen_hub`, and `chargen_rules` pass).

## Context
- [DS chargen screens](/tasks/ds-chargen-ui.md)
- [Character rules](/gameplay/character-rules.md)
- [Chargen screens: gender, race, class and alignment](/tasks/chargen-race-class.md)

## Approach
- Abilities screen: rolls DS1's `best of 4 x (4d4+4) + racial mod` (floored at class minimum from `abclasrq.2da`, capped at `20 + mod` from `abracerq.2da` + `abracead.2da`), with BG2-style `+`/`-` point pool, Total Roll display, Reroll, Store, and Recall.
- Weapon Proficiencies screen: reads `weapprof.2da`, `profs.2da`, `profsmax.2da`; allocates starting slots for the character's DS1 starting level (level 3 single / level 2-2 or 2-2-3 multi) up to `min(profsmax, weapprof)` stars per weapon, with weapon descriptions.
- Thief Skills screen: shown for any class containing Thief; reads `skills.2da` (`40 + 25 * (thief_level - 1)` points across PP, OL, FT, MS, HS) with `+`/`-` controls and racial/DEX bonus preview.

## Done when
Scenario `chargen_abilities_skills` drives ability rolling/redistribution/store/recall, proficiency star allocation (respecting class caps), and thief skill allocation, checking the resulting PC stats in-engine.

## Depends on
- [Chargen screens: gender, race, class and alignment](/tasks/chargen-race-class.md).
