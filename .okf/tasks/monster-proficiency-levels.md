---
type: task
title: 'Monster proficiency by class and level'
description: 'Classed monsters get weapon stars from their DS class and level (profs.2da rules, fighters specialise); THAC0 is raised by the stars to-hit bonus so the chance to hit stays DS1s; the damage bonus is kept.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/cre-proficiencies.md]
touches: [tools/actors.py, tests/scenarios/creature_equipment.json]
tags: [combat, rules, creatures]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T21:00:00Z
---

# Monster proficiency by class and level

## Goal
User request (2026-11-26): monsters should have weapon skills that match their level, with THAC0 adjusted to compensate. User decisions: **offset** THAC0 so the total chance to hit is DS1's; **keep** the specialisation damage bonus; harder difficulties should make monsters more likely to hit (idea: [Difficulty raises monster to-hit](/ideas/difficulty-monster-tohit.md)).

Result: `actors.monster_stars` gives stars by the PC slot rules for the monster's DS class and level, specialising in the wielded weapon; THAC0 rises by that weapon's wspecial hit bonus. Arant (fighter 8): 4 stars, THAC0 13 -> 15; arena guard (fighter 3): 3 stars, 18 -> 20. creature_equipment checks Arant. All scenarios pass.

## Context
[Character rules](/gameplay/character-rules.md), Proficiencies. Monster records carry DS classes `[[class id, level]]` (1-4 cleric, 5-8 druid, 9 fighter, 10 gladiator, 11 preserver, 12 psionicist, 13-16 ranger, 17 thief, 18 defiler, 19 templar). Their THAC0 already follows class and level. Monster CREs have class 0 (rabbit template), so GemRB applies wspecial (to-hit, damage) from GetProficiency but never wspatck (RefreshPCStats runs only for player classes): DS attacks per round stay. A weapon with 0 stars costs a class-0 creature -4.

## Approach
- As built (PC rules from `rules.PROF_SLOTS`, best over the monster's classes): the initial slots give 1 star per carried weapon (wielded first, then in DS order), then the wielded one up to 2 (profsmax at level 1); each later slot (level // rate, as GemRB's level-up gives them) adds a star to it up to the class cap (fighter/gladiator 5, ranger 2, others 1). Weapons left without a slot get 0 (-4 when used). Defiler counts as preserver, templar as cleric.
- THAC0 += `rules.WSPECIAL[stars][0]` of the wielded weapon, so its net to-hit equals DS1's.
- Classless monsters keep 1 star per weapon (cre-proficiencies).

## Done when
creature_equipment checks a classed fighter's stars and its offset THAC0 (DS THAC0 + wspecial hit bonus), and Arant's values.

## Depends on
- [Proficiency stars on creatures](/tasks/cre-proficiencies.md)
