---
type: task
title: 'Backstab immunity (0x124) on non-humanoid and backless monsters, DS1 and DS2'
description: 'Give every port monster the 2e PHB p87-88 rule excludes (not generally humanoid, or no definable back) opcode 0x124 Protection:Backstab in its CRE, so thief backstab and the rear-attack stand-in both skip it.'
status: draft
task_state: done
parent: monster-immunities-from-pdfs
priority: 3
size: S
depends_on: []
touches: [tools/actors.py, tools/build_ds2.py, tests/scenarios]
tags: [rules, creatures, ds1, ds2, 2e, combat]
verify: [backstab_immune_monster, rear_attack_busy]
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

## Result
**Result (agent, 2026-12-10):** done. `tools/actors.py` `backstab_immune(m, ds2)` keys the Backstab column of
[Monster defenses](/reference/2e-dark-sun/monster-defenses.md): DS1 by creature type (`special_atk` 1, 4-9, 11-15,
21-23, 26, 27, 32, 33) plus the type-0/31 kinds by name (Dust Devil, Insect Swarm, Otyugh, Silt Horror, Screamer Beetle,
Evard's Tentacle); DS2 by name (its defense codes mix kinds). `ActorBuilder.build` adds a permanent opcode 0x124
(`formats.FX_NO_BACKSTAB`, P2 = 1) to those CREs; summons use the same `D1C<oid>` CREs. Built check: every D1C CRE of
both games matches the rule (DS1 383 CREs, 37 immune kinds; DS2 498 CREs, 28 immune kinds; 0 mismatches). Beasthead
Giant counts as immune (PHB: giants only from a ledge; the port has none). Scenario `backstab_immune_monster`
(`--prove` OK: main FAIL 5/7, this build PASS 7/7): Torvak with forced backstab x10 and maximum damage rolls hits the
Dark Spider for 12 per hit, the Djinn for 48.
