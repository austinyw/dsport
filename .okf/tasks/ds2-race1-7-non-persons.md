---
type: task
title: 'DS2: race 1-7 records that are not people (zombies, Magnolia)'
description: 'DS2 gives some non-people a PC race code, so actors.cre_general marks them GENERAL 1 and Charm Person takes them: the Zombies (races 1, 6, 7), the jann Magnolia (race 6), perhaps Bit o''Tarrasque, Brainsniffer and Dream (race 1). A DS2 counterpart of NON_PERSON_OIDS, as DS1 has for the Rogue Shaman.'
status: draft
task_state: proposed
parent: ds2-race12-persons
priority: 5
size: S
touches: [tools/actors.py]
tags: [rules, spells, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# DS2: race 1-7 records that are not people
## Context
[ds2-race12-persons](/tasks/ds2-race12-persons.md) sorted the race-0 and race-12 records. The names in races 1-7 of `extract/ds2/records/monsters.json` also hold some that look like non-people: Zombie (races 1, 6 and 7), Magnolia (race 6; "daughter of the Sultan of all the jann", strings @1554), Bit o'Tarrasque, Brainsniffer and Dream (race 1). Only the names were read, not the figures or the rest of the dialogue.
## Why
The book rule: Charm Person takes PC races only. A zombie is undead and a jann is a genie.
## Approach
1. Check each record's figure and dialogue. Add a `DS2_NON_PERSON_OIDS` set used by `cre_general(m, ds2=True)`; decide whether the zombies should be GENERAL 4 UNDEAD instead of 255.
2. Extend the scenario `ds2_race12_persons` with one of them.
## Done when
The checked non-people are not GENERAL 1 in the DS2 build and a scenario shows one left uncharmed.
