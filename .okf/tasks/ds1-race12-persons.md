---
type: task
title: 'DS1: which race-12 records are people (Charm/Hold Person)'
description: 'DS1 stores some people as race 12 (Slave, Worker, Guard 248, Wagon Guard, Slave Leaders, Drummer, Magera, Tribesman/Ssurran...). Check what each is (figure, manual, cluebook) and mark the humans/demihumans GENERAL 1 HUMANOID so Hold Person takes them.'
status: draft
task_state: proposed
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
