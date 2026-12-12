---
type: task
title: 'DS2: book target rules for Charm Person, Haste and Slow'
description: 'Give DS2 spells the book target rules ds1-spell-target-filters recorded: Charm Person (DSSP003) persons only (opcode 5 param1 = GENERAL 1, which actors.cre_general now writes for DS races 1-7), Haste (30) and Slow (37) the creatures in the area closest first, any side, instead of an allies circle and everyone.'
status: draft
task_state: done
verify: [ds2_charm_person_persons_only, ds2_spell_conditions]
parent: ds1-spell-target-filters
priority: 4
size: S
touches: [tools/spells.py]
tags: [rules, spells, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# DS2: book target rules for Charm Person, Haste and Slow

## Context
[ds1-spell-target-filters](/tasks/ds1-spell-target-filters.md) (user decision 2026-12-11: the books' target rules) built them for DS1's SPLs and marks persons (DS races 1-7) GENERAL 1 HUMANOID in both games' CREs, and every PC but a thri-kreen. DS2's SPLs were left as they were: DSSP003 Charm Person charms anyone (Dark Sun boxed set PDF p92: PC races except thri-kreen, plus belgoi), Haste 30 is an allies-only circle (PHB p307: 1 creature/level in the area, closest to the centre first, any side).

## Why
The same book rule in both games; DS2's Charm Person on a monster should do nothing.

## Approach
1. DSSP003: `cond(5, FIGHT, p1=1)` (GemRB `fx_set_charmed_state` skips a target whose GENERAL is not param1). Check DS2's race codes (charrec +0x12) 1-7 are the PC races for its people (the race-12/15 NPCs stay non-persons unless checked).
2. Haste/Slow: decide whether "any side" is wanted for a buff the caster aims (a user question if unclear); GemRB cannot cap the count at 1/level.

## Done when
A DS2 scenario shows Charm Person charming a person and not a monster.

## Result
Charm Person DSSP003 charms persons only: opcode 5 param1 1 (GemRB `fx_set_charmed_state` returns FX_NOT_APPLIED when GENERAL differs), GENERAL 1 being `actors.cre_general`'s DS races 1-7 (DS2 charrec +0x12 = DS1's PC codes: 8 thri-kreen, 9+ monsters; `ds2-field-map`). `spells.py --selftest` checks it. Scenario `ds2_charm_person_persons_only` (D2RG32): Draxan D1C00208 (race 1) and Air Elemental D1C00422 (race 14, no charm immunity among its CRE effects 292/120), both hostile, save vs spell 25, MR 0; Player1 casts DSSP003 at each. `harness.py --prove`: main's game FAIL (Air Elemental EA 6 state 0x2000, charmed), this build PASS (Draxan EA 6 state 0x2000; Air Elemental EA 255 state 0x0). Gate: 13/13 DS2 and DS1 suites passed. Slow 37 is already `('B', 160)`, everyone but the caster (the book's any side). Haste 30 stays an allies circle: an any-side Haste needs a new circle shape and a `dscombat` aim rule so an AI caster does not haste its foes, filed as [ds2-haste-any-side](/tasks/ds2-haste-any-side.md). GemRB cannot cap either at 1 creature/level, closest first. DS2's race-0 and race-12 records include people (VA Member, Guard, Farmer, Aravinda...) that stay GENERAL 0: [ds2-race12-persons](/tasks/ds2-race12-persons.md).
