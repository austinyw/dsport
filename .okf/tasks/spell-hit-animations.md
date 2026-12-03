---
type: task
title: 'Fire damage looks for missing hit animations (SPFIRIMP, SPBURN, SPDUSTY2)'
description: 'Casting DSSP028 Fireball logs ResourceManager errors for SPFIRIMP.bam, SPBURN.bam and SPDUSTY2.bam and warnings for the FIRE and HIT_07 sounds: GemRB plays a damage-type hit effect the demo data lacks.'
status: draft
task_state: done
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

## Result (2026-12-03)
- GemRB reads the hit animations from `damage.2da` (19 rows, Actor.cpp `DAMAGE_LEVELS`) and falls back to BG2's names hardcoded in Actor.cpp; the darksun game type has no `unhardcoded/darksun`, so the fallback ran. The hit sounds `FIRE` and `HIT_0<n>` are named in code (`Actor::PlayHitSound`), with no table.
- `tools/spells.py` now writes `damage.2da` with `*` in every row (no animation) and 50 ms silent `FIRE.wav`, `HIT_05.wav`, `HIT_06.wav`, `HIT_07.wav` (`HIT_06` showed up in bout_pacing's Cone of Cold). `creature_spell_damage` now logs only the unrelated STON10L (save-ston10l-warning) and CHA_sm00 warnings.
- Tests: `harness.py --all` all PASS except bout_pacing; bout_pacing alone failed 2 of 3 runs with this change and 1 of 3 with its override files removed (dice: the rampager outlives Celgor's spells), filed as bout-pacing-celgor-dies.
- Follow-ups: spell-hit-effects-ds1 (DS1's own hit visuals/sounds instead of none; also weapon `HIT_03A`), cha-sm00-sound-warning, bout-pacing-celgor-dies.
