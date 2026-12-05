---
type: task
title: 'DS1 spell cast and missile effects (cast FX/sound, thrown missile, area FX over the area)'
description: 'DS1 power records also name a cast FX (+13), cast sound (+15), thrown missile (+16) and its sound (+19), and the area FX of the AoE template; the port plays only the hit visual and sound.'
status: draft
task_state: proposed
parent: spell-hit-effects-ds1
priority: 7
size: M
depends_on: [/tasks/spell-hit-effects-ds1.md]
touches: [tools/spells.py, tools/build_game.py]
tags: [spells, gui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS1 spell cast and missile effects

## Goal
A DS1 spell's casting and flight look and sound as in DS1, beyond the hit effect spell-hit-effects-ds1 added.

## Context
- The DS1 power record (DSUN.EXE file `0x41F70 + 0x20 * (id - 1)`, layout in ref/opends `docs/reference/object-formats.md`, "+13 cast FX ref" ...): cast FX object +13 (Magic Missile 8007, BMP 2340), cast sound +15 (BVOC 72-84), thrown +16 (missile kind; 255 none), thrown sound +19 (71-75). ref/opends `spell-effects.md` step 13: the missile animation runs through `0x600:0x43` / `0x600:0x4d`.
- Area spells (Fireball 8405, Ice Storm 8412, Flame Strike 8406): the AoE template's FX object (rows at file `0x41C10`, FX at +3) is a single image; the port plays it once per target hit (held 8 frames). How DS1 draws it over the area (per cell? once at the centre?) is not traced.
- GemRB: SPL casting graphics (`cgtable.2da`, see gemrb-facts "Spell casting sound name"), PRO travel BAM (`DSBOLT` is a stand-in), PRO explosion animation.

## Done when
Magic Missile and Fireball cast with DS1's cast sound and visual, fly with DS1's missile and sound, and Fireball's area FX is drawn as DS1 draws it (with the DSUN.EXE evidence in the concept).
