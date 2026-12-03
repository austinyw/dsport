---
type: task
title: 'Fire damage looks for missing hit animations (SPFIRIMP, SPBURN, SPDUSTY2)'
description: 'Casting DSSP028 Fireball logs ResourceManager errors for SPFIRIMP.bam, SPBURN.bam and SPDUSTY2.bam and warnings for the FIRE and HIT_07 sounds: GemRB plays a damage-type hit effect the demo data lacks.'
status: draft
task_state: open
priority: 6
size: S
depends_on: [/tasks/creature-spell-spl.md]
touches: [tools/spells.py]
tags: [spells, gui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T20:30:00Z
---

# Fire damage looks for missing hit animations

## Goal
Spell damage logs no missing-resource errors: find where GemRB picks the hit animation and sound per damage type (the damage opcode's visual table, e.g. `unhardcoded` damage 2DAs or the game's own), and either ship small stand-ins built from DS1 art or point the table at none.

## Context
- Seen in `creature_spell_damage` (tests/scenarios), 2026-12-02: after ApplySpellRES DSSP028 the log shows `Couldn't find 'SPFIRIMP.bam'`, `'SPBURN.bam'`, `'SPDUSTY2.bam'`, `FIRE` and `HIT_07` sounds.
- [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "Spell files".

## Done when
`creature_spell_damage` runs with none of these errors in its log summary.
