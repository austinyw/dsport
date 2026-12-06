---
type: task
title: 'DS1: convert the 18 scroll spells without an SPL so their scrolls can be copied'
description: 'Only Turn Pebble to Boulder (DSSP054) of the 19 DS1 wizard scroll spells has an SPL, so the other 18 scrolls stay plain items with no cast or learn header. Convert those spells in tools/spells.py.'
status: draft
task_state: in-progress
parent: ds1-scroll-learning-int
priority: 5
size: L
touches: [tools/spells.py, tools/items.py, tests/scenarios/difficulty_monster_tohit.json]
tags: [rules, spells, items]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS1: convert the 18 scroll spells without an SPL so their scrolls can be copied

## Context
[ds1-scroll-learning-int](/tasks/ds1-scroll-learning-int.md) made DS1 wizard scrolls copyable (`items.scroll_headers`: a cast header plus an opcode-147 learn header). It only does this when the spell has an SPL in `spells.SPELLS`, and only the creature spell sets' spells have one. Of the 19 scroll spells (record `quantity` = DS1 spell id, RDFF 1400-1418), only 54 Turn Pebble to Boulder is converted. The missing ones are 1 Armor, 5 Color Spray, 6 Enlarge, 12 Wall of Fog, 20 Mirror Image, 25 Web, 27 Dispel Magic, 29 Flame Arrow, 32 Hold Undead, 34 Melf's Minute Meteors, 39 Spirit Armor, 45 Fire Shield, 48 Minor Globe of Invulnerability, 51 Rainbow Pattern, 53 Stoneskin, 64 Hold Monster, 66 Monster Summoning III, 67 Summon Shadow (catalogue: `ref/opends/docs/catalogues/spell-catalogue-ds1.md`). Most of them are buffs, holds or summons, not damage, so they need new effect mappings.

## Approach
1. Add the spells to `spells.SPELLS` with GemRB opcodes for their DS effects (follow `.okf/gameplay/creature-spell-sets.md` "Spell files").
2. The scrolls then get their headers with no other change. Update the `difficulty_monster_tohit` step that expects only DI01416 to be readable.
3. PC preservers have no spellbook yet (chargen gives them no wizard spells), so check how this fits with PC spellcasting.

## Done when
All 19 DS1 wizard scrolls are copyable and castable, and all scenarios pass.
