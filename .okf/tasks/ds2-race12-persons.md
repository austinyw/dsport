---
type: task
title: 'DS2: mark the race-0 and race-12 people as persons (GENERAL 1)'
description: 'DS2 records of race 0 (36) and 12 (63) include people (VA Member, Guard, Farmer, Aravinda, Danya, Scout, Speaker...) beside monsters (Umber Hulk, Tarrasque, drakes, golems); actors.cre_general gives them GENERAL 0, so Charm Person / Hold Person skip them. A DS2 PERSON_OIDS list, as DS1 got in ds1-race12-persons.'
status: draft
task_state: done
parent: ds2-spell-target-filters
priority: 4
size: S
touches: [tools/actors.py]
tags: [rules, spells, ds2]
verify: [ds2_race12_persons, ds2_charm_person_persons_only]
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

## Findings (2026-12-17)
Grouped the race-0, race-12 and race-15 records of `monsters.json` by their figure (`bmp_num`, frames in `extract/ds2/img/objex/bmp`) and read their dialogue (`work/ds2/src/text/strings.tra`). Most names the task listed as people belong to non-human races, so by the book rule (PC races but thri-kreen) they are not persons, as DS1's ssurrans and magera are not.

| Records | What they are | Evidence | Person |
|---|---|---|---|
| Scout 456 | halfling | halfling figure 2451 (Donno, Snaggle, Warrior: race 6); @2673 "The halfling puts his finger to his lips" | yes |
| VA Member 167, 170 | Veiled Alliance humans | figures 2433 / 2430 of Blick and Chander (race 1) | yes |
| Female Hlfgnt 309 | half-giant (unplaced) | its name | yes |
| Race-12 Guard 54, 124-126, 162, 179, 221, 222, Farmer, Speaker, Verini, Verini Child, Brotel, Elovan, Fori, Galinix, Jakath, Kell, Nortemus, Prosser, Rhone, Silvan, Talo, Winter, Xarax, Yerath, Zydeko | verini | one tailed frog-like body in ten colours (2850-2863); creature type 15; @386 "a race of intelligent amphibians" | no |
| Race-0 Guard 374, 375, 468, 472-477, Treasure Guard 372, 373, Jann 108, 228, Masina, Jerrid, Asim Drac, Alhena | jann | figures 2457-2459, 2413, in the jann camp D2RG3B; Alhena has the jann guards' stats and is their "zealous guardian" (@5238) | no |
| Kiril, Davin, Gilad, Velden, Danya, Helmine, Melantha | silt giants | giant figures 2469-2472; @7827 "One of our women did go ... one runty giant"; @8135 "The only silt giant with no tribe"; Danya (no figure, unplaced) is Gilad's wife (@7513) | no |
| Aravinda | pyreen | @8271 | no |
| Ptar 139, Ptar's Friend 140 | beasthead giants | figures 914 / 1412 | no |
| Garzak 229 | psurlon | figure 849 | no |
| Lord Warrior 3 | kaisharga (undead) | the DS2 journal | no |
| Jestris, Senturnis, Solurnis, Tantris, Traxiss, Kartang (race 15 / 0) | yuan-ti, giant snakes | figures 2845-2849, 1757, 1758 | no |

## Result
`actors.DS2_PERSON_OIDS` = 167, 170, 309, 456 get GENERAL 1 in DS2. The task's wording expected a race-12 Guard to be charmed; that Guard is a verini, so the scenario `ds2_race12_persons` charms the Scout (race 12) and a VA Member (race 0) and shows the Guard and an Umber Hulk left alone. `harness.py --prove ds2_race12_persons`: main's game FAIL 7/9 (Scout and VA Member not GENERAL 1, not charmed), this build PASS 9/9.
Follow-up (proposed): [ds2-race1-7-non-persons](/tasks/ds2-race1-7-non-persons.md).
