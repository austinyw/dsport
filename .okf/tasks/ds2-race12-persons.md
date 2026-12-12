---
type: task
title: 'DS2: mark the race-0 and race-12 people as persons (GENERAL 1)'
description: 'DS2 records of race 0 (36) and 12 (63) include people (VA Member, Guard, Farmer, Aravinda, Danya, Scout, Speaker...) beside monsters (Umber Hulk, Tarrasque, drakes, golems); actors.cre_general gives them GENERAL 0, so Charm Person / Hold Person skip them. A DS2 PERSON_OIDS list, as DS1 got in ds1-race12-persons.'
status: draft
task_state: proposed
parent: ds2-spell-target-filters
priority: 4
size: S
touches: [tools/actors.py]
tags: [rules, spells, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# DS2: mark the race-0 and race-12 people as persons

## Context
[ds2-spell-target-filters](/tasks/ds2-spell-target-filters.md) made DS2's Charm Person DSSP003 match GENERAL 1 HUMANOID, which `actors.cre_general` writes for DS races 1-7 only; with `ds2=True` it skips DS1's `PERSON_OIDS` / `NON_PERSON_OIDS`. `extract/ds2/records/monsters.json` race counts: 1: 115, 12: 63, 0: 36, 6: 30, 7: 24, 2: 15, 16: 15, 15: 11, 14: 10, 9: 9, 3: 6, 5: 3, 4: 2, 8: 1.
- race 12 names: Aravinda, Brotel, Elovan, Farmer, Fori, Galinix, Garzak, Guard, Jakath, Kell, Lord Warrior, Nortemus, Prosser, Ptar, Ptar's Friend, Rhone, Scout, Silvan, Speaker, Talo, Verini, Verini Child, Winter, Xarax, Yerath, Zydeko (people?) beside Aurumvorax, Beasthead Giant, Earth Drake, Feyr, Intellect Devourer, golems, Psurlon, Shambling Mound, Snappersaw, Sundew, Tarrasque, Umber Hulk (monsters).
- race 0 names: Alhena, Danya, Davin, Gilad, Guard, Helmine, Jerrid, Kiril, Masina, Melantha, Treasure Guard, VA Member, Velden, Female Hlfgnt (people?) beside drakes, Dust devil, Giant Snake, Jann, Kartang, Mordenkainen's Sword.

## Why
The book rule (Dark Sun boxed set p92/p97: PC races but thri-kreen, plus belgoi, aarakocra, anakore, gith for Hold Person): a DS2 guard or farmer is a person.

## Approach
1. Decide each record from its sprite/dialogue (as ds1-race12-persons did), a `DS2_PERSON_OIDS` set in `actors.py`, `cre_general(m, ds2=True)` using it.
2. A DS2 scenario: Charm Person charms a race-12 Guard, not an Umber Hulk.

## Done when
The listed people are GENERAL 1 in the DS2 build and a scenario shows one charmed.
