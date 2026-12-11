---
type: task
title: 'DS1: which race-12 records are people (Charm/Hold Person)'
description: 'DS1 stores some people as race 12 (Slave, Worker, Guard 248, Wagon Guard, Slave Leaders, Drummer, Magera, Tribesman/Ssurran...). Check what each is (figure, manual, cluebook) and mark the humans/demihumans GENERAL 1 HUMANOID so Hold Person takes them.'
status: draft
task_state: done
verify: [ds1_race12_persons, ds1_hold_person_persons_only]
parent: ds1-spell-target-filters
priority: 5
size: S
touches: [tools/actors.py]
tags: [rules, spells]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# DS1: which race-12 records are people

## Context
[ds1-spell-target-filters](/tasks/ds1-spell-target-filters.md) marks DS races 1-7 as persons (Dark Sun boxed set p92/p97: all PC races but thri-kreen, plus belgoi, aarakocra, anakore, gith). DS1 also has race-12 records with person names and class 9 level 6 (Slave x8, Worker x2, Guard 248, Wagon Guard 94, Slave Leaders 69, Drummer 322-325, Magera, Shaman Follower, Ssovan, Laussa, Tribesman, Ssurran; First Folk/Outcast/Undermt Folk class 12). Ssurran are lizard men (MC2 p104), not persons by the DS list. The rest are not identified.

## Why
If a Slave is a human, the book rule says Hold Person holds it; the port does not.

## Approach
Look at each record's figure (sprite) and where it appears (cluebook, dialogue). Add the people to a `PERSON_OIDS` set in `actors.cre_general`.

## Done when
Every race-12 record with a person's name is checked and the people are GENERAL 1.

## Findings (2026-12-11)
Grouped the 48 race-12 records by their OJFF sprite (OJFF +12 BMP) and read their dialogue (`work/ds1/src/text/strings.tra`, `dlg/`, area YAMLs). BMP 48 (15 frames) is one orange, tusked brute; BMP 809/815 (Slave 67/68) and 64/65/71 (the Drummers) are the same body with a chest, bowl or drum. DS1 draws its magera and many named people with it, so the figure does not decide; the text does.

| Records | What they are | Evidence | Person |
|---|---|---|---|
| Blind One 12, 140 | a former slave, telepath | @1849 "my tongue was cut out when I was made a slave" | yes |
| Slave 67, 68, 80, 129, 130, 138, 139, 141 | Balkazar's / the Blind One's slaves (region 0E) | G2160001: "he", mute, "Do not frighten the slaves"; S2179748: the Blind One's followers | yes |
| Slave Leaders 69 | the defiler Balkazar's overseers (region 0E) | G2150001 "Get back to work...", "Balkazar is expecting me" | yes |
| Worker 137, 251 | slaves at work (251 in region 0E; 137 unplaced) | same scripts as the slaves (DS251.baf with DS12/DS138) | yes |
| Wagon Guard 94 | the pilgrims' wagon guards (region 08) | @1158 "The magera killed the men before we arrived" | yes |
| Magera 71, 146, 252 | DS1's brutes, raiders | @1551 "bands of the brutes", @2039 | no |
| Drummer 322-325 | magera with drums (region 02) | @146 "intent on its duty"; magera body with a drum | no |
| Guard 248 | magera guard (region 02) | region 02 holds the Drummers and their captive Jasmine (@163 "The magera are going to sacrifice me", her dialogue G0760063) | no |
| Ssurran 84, Tribesman 241, Laussa 238, Ssovan 240, Shaman Follower 133 | ssurran lizard men | BMP 280 / 2401 lizard figure, creature type 19 (MC2 p104), @581 "those lizards" | no |
| First Folk 135, Outcast 39, Undermt Folk 51 | small grey-blue figure (BMP 1342), class 12 | DS1 tables bit 5 already make them immune to charm/hold | no |
| Styr 99 | grey stone figure (BMP 686), no class | not a PC race | no |

`actors.PERSON_OIDS` holds the yes rows; `cre_general(m, ds2)` writes GENERAL 1 for them in DS1 only (DS2 record ids differ). Scenario `ds1_race12_persons`: a spawned Slave is GENERAL 1 and Hold Person holds it; a Magera is not and stays free.

Side finding: Rogue Shaman 77 is race 1 (a person) but uses the ssurran figure BMP 280 and creature type 19: proposed [ds1-rogue-shaman-ssurran](/tasks/ds1-rogue-shaman-ssurran.md).

## Result
`actors.PERSON_OIDS` (15 DS1 race-12 records: Blind One, Slaves, Slave Leaders, Workers, Wagon Guard) get GENERAL 1, so Hold/Charm Person take them; Magera, Drummers, Guard 248, the ssurrans, First Folk and Styr stay non-persons (table above). `harness.py --prove ds1_race12_persons`: main's game FAIL 5/7, this build PASS 7/7.
