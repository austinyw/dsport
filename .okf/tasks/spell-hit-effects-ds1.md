---
type: task
title: 'Spell damage shows and sounds like DS1 (hit animation and sound per element)'
description: 'spell-hit-animations silenced GemRB''s BG2 hit effects (damage.2da of *, silent FIRE.wav, HIT_05-07.wav). Find what DS1 itself plays when a spell hits (DSUN.EXE, the spell''s element) and ship that instead.'
status: draft
task_state: done
priority: 8
size: M
depends_on: [/tasks/spell-hit-animations.md]
touches: [tools/spells.py]
tags: [spells, gui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Spell damage shows and sounds like DS1

## Goal
A spell hit looks and sounds as in DS1: if DS1 plays an animation or sound on the target per element (fire, cold, electricity, magic), convert it and point `damage.2da`'s MAIN/SPARKS rows and the `FIRE` / `HIT_05`-`HIT_07` sounds at it.

## Context
- spell-hit-animations (2026-12-03): `tools/spells.py` writes `damage.2da` with `*` in every row and 50 ms silent `FIRE.wav`, `HIT_05.wav` (electricity), `HIT_06.wav` (cold), `HIT_07.wav` (magic), because GemRB hardcodes those names (Actor::PlayDamageAnimation, Actor::PlayHitSound).
- Weapon hits also look for GemRB's `HIT_0<type><armor letter>` (e.g. `HIT_03A`, crushing on armor 0, 3x in bout_pacing, 2026-12-03); same choice: DS1's weapon hit sound or a stand-in.
- [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "Spell files", "Hit effects".

## Done when
Fireball and Magic Missile on a creature play DS1's own hit visual/sound (or the task records, with the DSUN.EXE evidence, that DS1 plays none), and `creature_spell_damage` logs no missing resources.

Result (2026-12-04): DS1 plays a hit visual and sound per spell, not per element: the DSUN.EXE power record's hit object (+0x14, or the AoE template's FX object when -1) and hit sound (+0x16, BVOC 94-98). `spells.HIT_FX` (selftest cross-checks DSUN.EXE) puts opcode 215 `D1E<oid>` and 174 `D1S<nnn>` first in every DS1 SPL header; `build_game` writes the BAMs with `sprites.effect_bam`. `creature_spell_damage` logs D1E08211/D1S097 (Magic Missile) and D1S095 (Fireball), no missing D1E/D1S, and its `fireball_hit` shot shows DS1's fire splat on each target. damage.2da and the silent FIRE/HIT_05-07 stay (GemRB's own per-type effects). Follow-ups: spell-cast-missile-fx-ds1, ds2-spell-hit-effects, weapon-hit-sound-ds1.
