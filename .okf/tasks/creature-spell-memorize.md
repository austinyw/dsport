---
type: task
title: 'Give DS1 casters their spell set as memorised spells'
description: 'actors.py writes each creature spell set into the CRE as known and memorised spells, with the cast counts DSUN.EXE derives from class, level and hit points, keeping the creature class 0.'
status: draft
task_state: open
priority: 4
size: M
depends_on: [/tasks/creature-spell-spl.md]
touches: [tools/actors.py, tools/vendor/ds1_parsers.py]
tags: [creatures, spells]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T12:00:00Z
---

# Give DS1 casters their spell set as memorised spells

## Goal
Every CRE built from a monster with `spell_set` > 0 has the set's SPLs known and memorised, as many casts per spell as DSUN.EXE gives it.

## Context
- Sets, slot rule and the creatures per set: [Creature spell and psionic sets](/gameplay/creature-spell-sets.md). Read the sets from DSUN.EXE at build time (offsets there); don't hard-code them.
- The cast count (slot rows at `DS:0664`/`DS:0678`, scaled by current / record HP, dealt round-robin over the set's spells): exe reference "A creature's casts" (`ref/yuan-ti/.github/instructions/dsun-exe-reference.md`) and yuan-ti `CombatRules.SpellSlots`. Read the rows from the exe too.
- Monster CREs stay class 0 ([Character rules](/gameplay/character-rules.md)); memorisation entries need no class. Check that GemRB keeps memorised spells for class-0 creatures on load (Spellbook / CREImporter).
- Wyverns have set 8 and no class: DS gives them no slots, so no casts (check against the exe).

- Caster level (creature-spell-spl, 2026-12-02): the DSSP SPLs scale by extended header per level 1-9; GemRB's `Spell::GetHeaderIndexFromLevel` uses header 0 for level 0, so check what caster level GemRB gives a class-0 CRE (`Actor::GetCasterLevel`) and make Celgor's Fireball a level-9 one.

## Done when
A unit test: Celgor ("Defiler", defiler 9, set 1) gets the casts the exe rule gives (numbers stated in the test); a dumped CRE lists them memorised; the CRE loads in GemRB.
