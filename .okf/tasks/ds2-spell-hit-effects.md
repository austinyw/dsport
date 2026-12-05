---
type: task
title: 'DS2 spells play DS2''s own hit visual and sound'
description: 'DS1 SPLs play the hit FX object and hit sound of their DSUN.EXE power record (spells.HIT_FX); DS2 SPLs play none yet.'
status: draft
task_state: proposed
parent: spell-hit-effects-ds1
priority: 7
size: M
depends_on: [/tasks/spell-hit-effects-ds1.md]
touches: [tools/spells.py, tools/build_ds2.py]
tags: [ds2, spells]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS2 spells play DS2's own hit visual and sound

## Goal
Each DS2 SPL (`spells.DS2_SPELLS`) starts with opcode 215 (the hit FX object's one-shot BAM) and 174 (the hit sound, `D2S<nnn>`), as the DS1 SPLs do.

## Context
- DS1 (spell-hit-effects-ds1): `spells.HIT_FX`, `hit_effects()`, `hit_fx_from_exe()`; the BAMs come from `sprites.effect_bam` in `build_game.translate_game` (DS1 only). See [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "Hit effects".
- DS2's power table is not in a resident record: ref/opends `spell-effects.md` section 1 says DS2 reads it from RESOURCE.GFF through the cached DATA-chunk getter (record 23 offset 3). Find the 32-byte records there (same layout?), then the AoE template table, and the FX objects in DS2's OBJEX.GFF.
- DS2 sounds are written as `D2S<nnn>` (`music.sound_effects(prefix='D2S')`).

## Done when
A DS2 Magic Missile and Fireball show and sound as in DS2 (FX and sound ids from DS2's data, checked in `spells.py --selftest`), and a DS2 scenario logs no missing hit resource.
