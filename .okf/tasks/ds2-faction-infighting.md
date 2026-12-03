---
type: task
title: 'DS2: monster faction infighting (allegiances 2, 3, 8..11)'
description: 'IE has one ally/enemy axis; DS2 allegiances 2/3/8..11 fight each other (hostility matrix at DS2 EXE 0x237dd). ds2-allegiance-ea collapses 2/3 to NEUTRAL and 8..11 to ENEMY, so these fights never happen.'
status: draft
task_state: open
priority: 8
size: M
depends_on: []
touches: [gemrb/baf/DSCOMBAT.baf, tools/actors.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2: monster faction infighting

**Opened (agent, 2026-12-03):** follow-up of [ds2-allegiance-ea](/tasks/ds2-allegiance-ea.md); see
[Allegiance and hostility](/gameplay/allegiance-hostility.md), "DS2: the allegiance enum".

## Found
- DS2's matrix: {2,7,8} fight {3,4,6,8..11}; {3,9,10} fight {2,5,6,8,11}. In the shipped records only
  Surrakina (id 10) is 3 at placement; scripts set 2 (3x), 3 (7x), 8 (38x), 9 (18x), 10 (14x), 11 (4x).
- `actions.DS2_ALLEGIANCE_EA` maps 2/3 to NEUTRAL and 8..11 to ENEMY, so e.g. an 8 never fights a 7.

## Do
- Find where the scripts use 2/3/8..11 (which encounters stage monster-vs-monster fights) and whether any is
  visible to the player. If one is, give the factions a CRE field the AI can test (e.g. SPECIFIC or
  a LOCALS variable) and a DSCOMBAT branch that attacks the matrix's foes; else close as not needed.

## Done when
A staged DS2 infight (if any exists) plays out in a harness scenario, or the task records why none needs it.
