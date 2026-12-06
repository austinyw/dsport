---
type: task
title: 'DS2 build: DSCOMBAT picks DS2 spells'
description: 'DSCOMBAT (tools/dscombat.py) rolls SpellWeights for DS1''s 18 set spells by DS1 SPIN id. DS2 casters now memorise DS2 ids (DSSP<DS2 id>), so DS2 needs its own weights and resrefs for the spells in its 13 sets.'
status: draft
task_state: open
priority: 4
size: M
depends_on: [/tasks/ds2-spell-spl.md]
touches: [tools/dscombat.py, gemrb/baf/DSCOMBAT.baf, tools/build_game.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS2 build: DSCOMBAT picks DS2 spells

**Filed (agent, 2026-12-04, from [ds2-spell-set-table](/tasks/ds2-spell-set-table.md)).**

## Goal
DS2 casters (Draxan, VA Members, Templars) pick and cast their DS2 set spells in combat the way DS does.

## Approach
- DS2 creatures get the same `DSCOMBAT` script, which checks `HaveSpellRES` for DS1 resrefs. After [ds2-spell-spl](/tasks/ds2-spell-spl.md) writes DS2 SPLs, generate a DS2 variant (its own name or a per-game BAF) from the DS2 sets (`creature_spells.CastRules('ds2').sets`, table in `.okf/gameplay/creature-spell-sets.md` "DS2 creature spell sets") and DS2's weights (find DS2's SpellWeights table in DSUN.EXE, as for DS1's 174-entry table).
- Until then a DS2 caster whose memorised resref matches a DS1 name in DSCOMBAT (DSSP009, 028, 033, 054, 059 ...) tries a `SpellRES` with no SPL in the DS2 build (GemRB `GSUtils.cpp` logs "Spell couldn't be found"); check it does not stall the creature's melee.

## Done when
A DS2 scenario shows Draxan casting a set-7 spell at the party.

Moved from [ds2-spell-effects](/tasks/ds2-spell-effects.md) (user, 2026-12-06): a DS2 scenario shows Aravinda casting Cure Serious Wounds on an ally and a set-8 Templar casting Steal Breath at the party, through their combat scripts (no `ForceSpellRES`), and the spells' effects land.
