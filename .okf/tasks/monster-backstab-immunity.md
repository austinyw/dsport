---
type: task
title: 'Backstab immunity (0x124) on non-humanoid and backless monsters, DS1 and DS2'
description: 'Give every port monster the 2e PHB p87-88 rule excludes (not generally humanoid, or no definable back) opcode 0x124 Protection:Backstab in its CRE, so thief backstab and the rear-attack stand-in both skip it.'
status: draft
task_state: proposed
parent: monster-immunities-from-pdfs
priority: 3
size: S
depends_on: []
touches: [tools/actors.py, tools/build_ds2.py, tests/scenarios]
tags: [rules, creatures, ds1, ds2, 2e, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# Backstab immunity on non-humanoid and backless monsters

**Opened (agent, 2026-12-10):** from [monster-immunities-from-pdfs](/tasks/monster-immunities-from-pdfs.md).

## Why
The 2e rule (PHB p87-88): the victim must be generally humanoid and have a definable back. Neither DS1 nor DS2 marks
any creature immune. Two tasks read one marker: [thief-stealth-mode](/tasks/thief-stealth-mode.md) (GemRB skips
backstab on stat IE_DISABLEBACKSTAB 175) and [combat-flank-backstab](/tasks/combat-flank-backstab.md) (the
rear-attack stand-in already tests stat 175, `tools/rearattack.py`).

## Do
1. Take the "Backstab" column of [Monster defenses](/reference/2e-dark-sun/monster-defenses.md) (DS1 and DS2 tables):
   every "no" gets a permanent CRE effect 0x124, Parameter2 = 1. Key it on the DS1 creature type / DS2 name, not
   per CRE by hand; check where `make_cre(effects=...)` is called (the `touches` paths are a guess).
2. A scenario: a thief's backstab on one immune creature does normal damage, on a humanoid it multiplies.

## Done when
Every "no" creature's CREs carry 0x124 in both games, and the scenario passes.
