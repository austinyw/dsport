---
type: task
title: 'Proficiency stars on creatures'
description: 'Party members and armed monsters have 0 stars in every proficiency, so they all take the non-proficiency to-hit penalty (-2..-4, -4 for non-PC classes) with real weapons.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/ds-proficiencies-skills.md]
touches: [tools/actors.py, tools/ie/formats.py]
tags: [rules, combat, creatures]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T19:30:00Z
---

# Proficiency stars on creatures

## Goal
Creatures fight with the proficiency they should have: pregens and party members get their class's starting stars (fighters may specialise), and monsters armed with a weapon get at least 1 star in it, so the non-proficiency penalty only hits characters who really lack the skill.

Result: actors.py gives every built creature 1 star (opcode 233) in each weapon it carries; creature_equipment checks Arant (long sword and bow 1, axe 0). No specialisation (DSUN.EXE has no proficiencies, DS data has no flag). Pregen stars moved to [DS1 party creation](/tasks/ds1-party-chargen.md): no pregens exist yet, so the scenario covers the monster only.

## Context
[Character rules](/gameplay/character-rules.md), Proficiencies. Since ds-proficiencies-skills every weapon ITM names its proficiency stat (0x31). CREs carry no proficiency effects, so `GetProficiency` returns 0 for every real weapon. Natural attacks (FIST items, 254) are already proficient. BG2 CREs store proficiencies as opcode 233 effects (param2 = stat, param1 = stars).

## Approach
In actors.py, add an opcode-233 effect for the proficiency of each equipped weapon. Monsters get 1 star, and DS warriors 2 if the DS data marks them as specialised (check the monster records). Pregen party members get stars from their class (profs.2da FIRST_LEVEL) in the weapons they carry.

## Done when
A scenario shows an armed monster and a party fighter with stars in their weapon (GetPlayerStat on the proficiency stat, or a to-hit value without the penalty).

## Depends on
- [Proficiencies and thief skills](/tasks/ds-proficiencies-skills.md)
