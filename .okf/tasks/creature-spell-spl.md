---
type: task
title: 'Convert the DS1 spells in creature spell sets to SPL'
description: 'Build SPL files for the 18 distinct spells DS1 creature spell sets use (Magic Missile, Fireball, Hold Person, ...), with damage, save and duration from the DS1 spell catalogue, so caster CREs can memorise them.'
status: draft
task_state: done
priority: 4
size: M
depends_on: []
touches: [tools/spells.py, tools/build_game.py, tests/scenarios/creature_spell_damage.json, .okf/gameplay/creature-spell-sets.md]
tags: [creatures, spells]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T12:00:00Z
---

# Convert the DS1 spells in creature spell sets to SPL

## Goal
One SPL per spell that a creature spell set lists, named by SPIN id (for example `DSSP009.SPL` Magic Missile), written by a new `tools/spells.py` during the build.

**Result (2026-12-02):** the build writes 18 `DSSP<id>.SPL` (`tools/spells.py`, `--selftest` checks Magic Missile, Fireball and Hold Person); scenario `creature_spell_damage` casts Magic Missile (5 damage) and Fireball (2) on Player1 in GemRB. Port choices in [the concept](/gameplay/creature-spell-sets.md), "Spell files". Follow-ups: [spell-area-projectiles](/tasks/spell-area-projectiles.md), [spell-hit-animations](/tasks/spell-hit-animations.md).

## Context
- The list and the ids: [Creature spell and psionic sets](/gameplay/creature-spell-sets.md) (sets 1-8; set 9 looks like a placeholder). Wizard spells 9, 19, 23, 28, 33, 46, 54, 59; priest spells 73, 79, 87, 96, 98, 109, 115, 120, 132, 137.
- Effects: the DS1 spell catalogue (`ref/opends/docs/catalogues/spell-catalogue-ds1.md`: range, duration, area, damage dice, save). Native first: GemRB opcodes (damage 12, hold, fear, blindness, disease, poison); a BG2 SPL from the demo assets as a template where one matches. Names from SPIN text (`RESOURCE.GFF`).
- `tools/rules.py` already has an `spl(effects, target)` writer.
- Split out of [creature-spellcasting](/tasks/creature-spellcasting.md).

## Done when
The build writes the SPLs, a unit test checks the Magic Missile and Fireball headers and damage, and GemRB loads them (casting one from the harness or a scenario shows the damage).
- `harness.py --all -j3`: 102/103; `init_arm_sets` failed (also alone), the known [init-arm-sets-flaky](/tasks/init-arm-sets-flaky.md).
