---
type: task
title: 'DS1: Rogue Shaman 77 is race 1 but drawn and typed as a ssurran'
description: 'DS1 record 77 Rogue Shaman is race 1 (human, a person for Hold/Charm Person) but uses the ssurran figure BMP 280 and creature type 19 like the Shaman Follower, Laussa and Ssovan. Decide whether it is a ssurran (not a person, MC2 p104) and if so keep it out of GENERAL 1.'
status: draft
task_state: done
parent: ds1-race12-persons
priority: 5
size: S
touches: [tools/actors.py]
verify: [ds1_race12_persons, ds1_hold_person_persons_only]
tags: [rules, spells]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# DS1: Rogue Shaman 77, race 1 or ssurran

## Context
[ds1-race12-persons](/tasks/ds1-race12-persons.md) grouped DS1 records by sprite: BMP 280 is the ssurran figure of Ssurran 84, Laussa 238, Ssovan 240 and Shaman Follower 133 (all race 12), and of Rogue Shaman 77, the one race-1 record using it. The monster-defenses table lists Rogue Shaman among the type-19 ssurrans (fire 50 %).

## Why
If the Rogue Shaman is a ssurran, the book rule (Dark Sun boxed set p97: persons are the PC races but thri-kreen) says Hold Person does not hold it; the port holds it because it is race 1.

## Approach
Read its dialogue and placement (strings.tra, area YAML) to see whether it is a ssurran or a human leading them. If a ssurran: a `NON_PERSON_OIDS` exception in `actors.cre_general`.

## Done when
Rogue Shaman 77's GENERAL follows what it is, with the evidence in this file.

## Result
Done 2026-12-11: Rogue Shaman 77 is a ssurran; `actors.NON_PERSON_OIDS` drops it from GENERAL 1 (DS1). ds1_race12_persons 9/9 and ds1_hold_person_persons_only 8/8 PASS.

## Evidence (2026-12-11)
- Dialogue G1290016 (`work/ds1/src/dlg`): "I am the shaman of the Tribe of the Chipped Fang" (@2060); the tribe's
  old spirits guard "our sacred treasure, hidden in the ruins" (@2072); "City troops ravage our village" (@2064).
- The oasis druid's reward (@3724): the treasure "is in some ruins ... Beware of the tribe of ssurrans who live
  there"; the merchant sold to "soldiers who were hunting ssurran" (@2365): the ruins' tribe is the ssurran tribe.
- Placement: D1RG0F has the Rogue Shaman (1194, 2466) in the middle of ten Shaman Followers 133 (race 12, ssurran
  figure); no human stands with them.
- Record: ssurran figure BMP 280 and creature type 19 like the other ssurrans; only the race byte says human.

Verdict: a ssurran (MC2 p104), not a person. `actors.NON_PERSON_OIDS = {77}` keeps its GENERAL at the template's 0
(DS1 only), so Hold/Charm Person (GENERAL 1) no longer take it. Scenario `ds1_race12_persons` now also spawns
D1C00077 and checks it is not GENERAL HUMANOID.
