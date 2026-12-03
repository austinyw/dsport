---
type: task
title: 'Give DS1 casters their spell set as memorised spells'
description: 'actors.py writes each creature spell set into the CRE as known and memorised spells, with the cast counts DSUN.EXE derives from class, level and hit points, keeping the creature class 0.'
status: draft
task_state: done
priority: 4
size: M
depends_on: [/tasks/creature-spell-spl.md]
touches: [tools/actors.py, tools/creature_spells.py, tools/ie/formats.py, tests/scenarios/creature_spell_memorize.json, .okf/gameplay/creature-spell-sets.md]
tags: [creatures, spells]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T12:00:00Z
---

# Give DS1 casters their spell set as memorised spells

## Goal
Every CRE built from a monster with `spell_set` > 0 has the set's SPLs known and memorised, as many casts per spell as DSUN.EXE gives it.

Result: done 2026-12-02; Celgor's Defiler has Magic Missile 5, Acid Arrow 4, Fireball 3, Ice Storm 2, Cone of Cold 1 memorised (selftest and scenario `creature_spell_memorize`).

## Context
- Sets, slot rule and the creatures per set: [Creature spell and psionic sets](/gameplay/creature-spell-sets.md). Read the sets from DSUN.EXE at build time (offsets there); don't hard-code them.
- The cast count (slot rows at `DS:0664`/`DS:0678`, scaled by current / record HP, dealt round-robin over the set's spells): exe reference "A creature's casts" (`ref/yuan-ti/.github/instructions/dsun-exe-reference.md`) and yuan-ti `CombatRules.SpellSlots`. Read the rows from the exe too.
- Monster CREs stay class 0 ([Character rules](/gameplay/character-rules.md)); memorisation entries need no class. Check that GemRB keeps memorised spells for class-0 creatures on load (Spellbook / CREImporter).
- Wyverns have set 8 and no class: DS gives them no slots, so no casts (check against the exe).

- Caster level (creature-spell-spl, 2026-12-02): the DSSP SPLs scale by extended header per level 1-9; GemRB's `Spell::GetHeaderIndexFromLevel` uses header 0 for level 0, so check what caster level GemRB gives a class-0 CRE (`Actor::GetCasterLevel`) and make Celgor's Fireball a level-9 one.

## Done when
A unit test: Celgor ("Defiler", defiler 9, set 1) gets the casts the exe rule gives (numbers stated in the test); a dumped CRE lists them memorised; the CRE loads in GemRB.

## Result (2026-12-02)
- `tools/creature_spells.py` reads the sets, class-code bytes (`DS:0664`) and slot rows (`DS:0678`) from DSUN.EXE and deals the casts; `ie/formats.make_cre(spells=)` writes known spells, one memorisation entry per type and level, and one memorised entry per cast; `actors.py` passes them for every monster. Details: [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "Memorised casts".
- Unit test `tools/creature_spells.py --selftest`: Celgor's Defiler (defiler 9, set 1) gets 5 4 3 2 1 casts of wizard levels 1-5: Magic Missile 5, Melf's Acid Arrow 4, Fireball 3, Ice Storm 2, Cone of Cold 1 (also half HP, a level 5 preserver, Father Garyn, Wyvern, Vrock); a written CRE is dumped and checked. The built `D1C00296.CRE` dumps the same.
- Scenario `creature_spell_memorize`: the CRE loads, joins the party, and GUIScript reads the same memorised counts and resrefs (class 0 keeps them).
- Caster level: class 0 falls back to `GetXPLevel` = the CRE level (9), so the Fireball uses its level-9 header.
- Not done here (in [creature-spell-ai](/tasks/creature-spell-ai.md)): DS's HP scaling at the first cast; the AI casting them.
