---
type: task
title: 'Psionics: give the Psychometabolism powers their DS1 effects'
description: 'The Psychometabolism powers in DSPSION.2DA are stub SPLs with no effect. Give each its DS1 effect (damage, condition, duration, range, area) from the catalogue and psionics-ds1-rules.'
status: draft
task_state: done
priority: 4
size: M
depends_on: [/tasks/psionics-ds1-rules.md]
touches: [tools/pregens.py, tools/spells.py, tests/scenarios]
tags: [ds1, rules, psionics]
verify: [psionics_psychometabolism]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# Psionics: give the Psychometabolism powers their DS1 effects

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Goal
Every Psychometabolism power (discipline column of `DSPSION.2DA`) does what it does in DS1.

**Result (2026-12-10):** all fourteen (145-158) carry effects in `tools/spells.py` `PSIONICS` (new helpers `on_caster`, `rolled`; DS1 hit visual/sound from DSUN.EXE); scenario `psionics_psychometabolism` passes (Life Draining: Seline 10->7 HP, Torvak max HP +2; Displacement: AC -2) and fails on main's build (`--prove`). Six powers depend on values an SPL cannot read and are approximated, listed in [Psionics](/gameplay/psionics.md) "Port effects"; follow-up [psionics-pm-exact-amounts](/tasks/psionics-pm-exact-amounts.md).

## Context
Sources: `ref/opends/docs/catalogues/spell-catalogue-ds1.md` (SPIN 139-172, type P: range, duration, area, damage word, effect code), [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), [Character rules](/gameplay/character-rules.md) (the `DSPS139-172.SPL` stubs and `DSPSION.2DA`, chargen psionics). Port decision: psionics are faked with innate SPLs and variables ([Port decisions](/decisions/port-decisions.md)).
- The creature spell SPLs in `tools/spells.py` (`dmg`, `cond`, area shapes, per-level range) are the model to follow.

## Do
- Write the effects into the `DSPSnnn.SPL` files (move them from `pregens.py` stubs to the `spells.py` machinery if that is simpler), with DS1's range, duration and area.
- One scenario casts a representative damage power and a representative condition power of the discipline on a creature and checks the game-set result (HP, state).

## Done when
No Psychometabolism power is a no-effect stub, the scenario passes, and the psionics concept lists each power's port effect.
