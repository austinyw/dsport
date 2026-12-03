---
type: task
title: 'Area projectiles for the DS1 area spells (Fireball, Ice Storm, Stinking Cloud, ...)'
description: 'The DSSP SPLs use no projectile (projectl.ids is empty), so Fireball, Lightning Bolt, Ice Storm, Cone of Cold, Stinking Cloud and Flame Strike hit only their target. Ship PRO files and projectl.ids rows with the DS area sizes.'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/creature-spell-spl.md]
touches: [tools/spells.py, tests/scenarios/bout_pacing.json]
tags: [creatures, spells]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T14:00:00Z
---

# Area projectiles for the DS1 area spells

## Goal
The area spells in `tools/spells.py` hit everyone in their DS area: a PRO V1.0 area projectile per shape (burst for Fireball, Ice Storm, Stinking Cloud, Flame Strike; line for Lightning Bolt; cone for Cone of Cold) with the catalogue's area size, listed in `projectl.ids`, and the SPL extended headers pointing at it (projectile index + 1, target type 4 for a point).

Result (2026-12-03): `tools/spells.py` writes 13 PRO V1.0 area projectiles (`DSPB040/080/020` bursts, `DSPL040` line, `DSPC040`-`DSPC360` cone per level) and `projectl.ids`; the six area spells target a point. Scenario `spell_area_fireball`: Fireball at a point between Player2 and Player3 hurts both, not the caster 300 px away. Sizes are guesses ([spell-area-size-check](/tasks/spell-area-size-check.md)).

## Context
- [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "Spell files": what the SPLs do now.
- Catalogue area column (`ref/opends/docs/catalogues/spell-catalogue-ds1.md`): Fireball 80, Ice Storm 80, Stinking Cloud 40, Flame Strike 20, Lightning Bolt 40, Cone of Cold 40/level. The DS unit against GemRB's search map is not known yet: check one against DS1 play or the exe.
- `build/ds1/override/projectl.ids` is empty today; GemRB's ProjectileServer reads `projectl.ids` and `<name>.PRO`.
- Also check the range guess there (DS range / 8).

## Done when
A scenario casts Fireball at a point between two creatures and both lose HP.
