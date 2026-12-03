---
type: task
title: 'DS2 build: memorised spells for DS2 creatures'
description: 'ActorBuilder gives DS2 creatures no spells: creature_spells.CastRules reads DS1 DSUN.EXE spell sets. Find the DS2 EXE spell-set and slot tables and the DS2 SPIN ids, then memorise them like DS1.'
status: draft
task_state: open
priority: 4
size: M
depends_on: []
touches: [tools/creature_spells.py, tools/actors.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: memorised spells for DS2 creatures

**Opened (agent, 2026-12-03):** follow-up of [ds2-build-actors](/tasks/ds2-build-actors.md).

## Found
- `actors.ActorBuilder` sets `self.casts = None` when `game.ds2`, so DS2 CREs carry no spells. `creature_spells.CastRules` reads DS1's DSUN.EXE spell sets (3FB9:0110) and slot rows, and its spells are DS1 SPIN ids (`DSSP<id>.SPL`).
- `extract/ds2/records/monsters.json` (`ds1_parsers.parse_ds2_monsters`) carries `spell_set` = charrec +56 and `psionic_set` = +64. ref/opends `object-formats.md` 2.4 marks the +56..65 tail "H positional": check the offsets first (Draxan, a templar, has set 7; VA Member, a preserver, 4).
- Spells for DS2 itself (DS2 SPIN ids 1..269 -> SPL) may not exist yet: check before starting.

## Do
- Find the DS2 EXE's spell-set table and slot rows (same role as DS1's), make `CastRules` take either game, and turn `ActorBuilder.casts` back on for DS2.

## Done when
DS2 casters (Draxan, VA Members) have their spells memorised in their CREs; DS1 CREs are unchanged.
