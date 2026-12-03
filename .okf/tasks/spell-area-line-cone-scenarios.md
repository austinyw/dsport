---
type: task
title: 'Scenarios for the line and cone area spells (Lightning Bolt, Cone of Cold)'
description: 'spell-area-projectiles ships DSPL040 (PEF_LINE) and DSPC040-360 (PAF_CONE) but only the Fireball burst is tested in game. Prove a line and a cone hit the right actors.'
status: draft
task_state: open
priority: 5
size: S
depends_on: [/tasks/spell-area-projectiles.md]
touches: [tests/scenarios/spell_area_line_cone.json, tools/spells.py]
tags: [creatures, spells]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Scenarios for the line and cone area spells

## Goal
A scenario shows Lightning Bolt (DSSP033) hitting two actors on the line from the caster to the point and not one off it, and Cone of Cold (DSSP059) hitting an actor in front of the caster and not one behind. Fix `tools/spells.py` if either shape misbehaves (speed 20 for both; a cone takes the caster's orientation toward the point).

## Context
- [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "Spell files" (area spells).
- `tests/scenarios/spell_area_fireball.json`: the arena floor setup (JumpToPoint Player2/3, ForceSpellPointRES at caster level 2, HP checks in py steps because the bout's narration dialog freezes triggers).
- GemRB `core/Projectile.cpp`: `LineTarget` (PEF_LINE with an area extension), `SecondaryTarget` / `InCone` (cone never hits the caster).

## Done when
`spell_area_line_cone` passes: line and cone hit exactly the expected party members.
