---
type: task
title: 'DS1: Rogue Shaman 77 is race 1 but drawn and typed as a ssurran'
description: 'DS1 record 77 Rogue Shaman is race 1 (human, a person for Hold/Charm Person) but uses the ssurran figure BMP 280 and creature type 19 like the Shaman Follower, Laussa and Ssovan. Decide whether it is a ssurran (not a person, MC2 p104) and if so keep it out of GENERAL 1.'
status: draft
task_state: proposed
parent: ds1-race12-persons
priority: 5
size: S
touches: [tools/actors.py]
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
