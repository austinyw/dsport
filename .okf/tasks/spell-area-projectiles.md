---
type: task
title: 'Area projectiles for the DS1 area spells (Fireball, Ice Storm, Stinking Cloud, ...)'
description: 'The DSSP SPLs use no projectile (projectl.ids is empty), so Fireball, Lightning Bolt, Ice Storm, Cone of Cold, Stinking Cloud and Flame Strike hit only their target. Ship PRO files and projectl.ids rows with the DS area sizes.'
status: draft
task_state: open
priority: 5
size: M
depends_on: [/tasks/creature-spell-spl.md]
touches: [tools/spells.py]
tags: [creatures, spells]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T14:00:00Z
---

# Area projectiles for the DS1 area spells

## Goal
The area spells in `tools/spells.py` hit everyone in their DS area: a PRO V1.0 area projectile per shape (burst for Fireball, Ice Storm, Stinking Cloud, Flame Strike; line for Lightning Bolt; cone for Cone of Cold) with the catalogue's area size, listed in `projectl.ids`, and the SPL extended headers pointing at it (projectile index + 1, target type 4 for a point).

## Context
- [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "Spell files": what the SPLs do now.
- Catalogue area column (`ref/opends/docs/catalogues/spell-catalogue-ds1.md`): Fireball 80, Ice Storm 80, Stinking Cloud 40, Flame Strike 20, Lightning Bolt 40, Cone of Cold 40/level. The DS unit against GemRB's search map is not known yet: check one against DS1 play or the exe.
- `build/ds1/override/projectl.ids` is empty today; GemRB's ProjectileServer reads `projectl.ids` and `<name>.PRO`.
- Also check the range guess there (DS range / 8).

## Done when
A scenario casts Fireball at a point between two creatures and both lose HP.
