---
type: task
title: 'Psionics: give the Telepathy powers their DS1 effects'
description: 'The Telepathy powers in DSPSION.2DA are stub SPLs with no effect. Give each its DS1 effect (damage, condition, duration, range, area) from the catalogue and psionics-ds1-rules.'
status: draft
task_state: done
verify: [psionics_telepathy]
priority: 4
size: M
depends_on: [/tasks/psionics-ds1-rules.md]
touches: [tools/pregens.py, tools/spells.py, tests/scenarios]
tags: [ds1, rules, psionics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# Psionics: give the Telepathy powers their DS1 effects

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Goal
Every Telepathy power (discipline column of `DSPSION.2DA`) does what it does in DS1.

## Context
Sources: `ref/opends/docs/catalogues/spell-catalogue-ds1.md` (SPIN 139-172, type P: range, duration, area, damage word, effect code), [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), [Character rules](/gameplay/character-rules.md) (the `DSPS139-172.SPL` stubs and `DSPSION.2DA`, chargen psionics). Port decision: psionics are faked with innate SPLs and variables ([Port decisions](/decisions/port-decisions.md)).
- The creature spell SPLs in `tools/spells.py` (`dmg`, `cond`, area shapes, per-level range) are the model to follow.

## Do
- Write the effects into the `DSPSnnn.SPL` files (move them from `pregens.py` stubs to the `spells.py` machinery if that is simpler), with DS1's range, duration and area.
- One scenario casts a representative damage power and a representative condition power of the discipline on a creature and checks the game-set result (HP, state).

## Done when
No Telepathy power is a no-effect stub, the scenario passes, and the psionics concept lists each power's port effect.

**Result (agent, 2026-12-10):** all fourteen Telepathy powers in `tools/spells.py` `PSIONICS` (159-172) with DS1's range, duration, save and hit effects (yuan-ti `SpellRules.Default.cs` rows; `HIT_FX` checked against DSUN.EXE by the selftest). Scenario `psionics_telepathy`: Psionic Blast leaves Player2 at a fifth of its HP, Ego Whip puts it to sleep (opcode 39). The psionic defence and the defence modes act only through a scripting-state marker until [psionics-psionic-defence](/tasks/psionics-psionic-defence.md) (proposed). Each power's port effect is in [DS1 psionics](/gameplay/psionics.md) "Port effects".

## Finish

### Finish refusal 1 (2026-12-10)

Reason: REFUSED prove-missing psionics_telepathy psionics-effects-telepathy: merge refused (nothing merged), the suite gate (finish-suite-gate): new scenario psionics_telepathy has no prove entry (D:\Downloads\gemrb\dsport\.claude\worktrees\psionics-effects-telepathy\build\prove.json): run `tools/harness.py --prove psionics_telepathy` in the worktree (after its build), or, for a scenario of behaviour that already worked, add `"covers_existing": "<reason>"` to it

Fix: ran `tools/harness.py --prove psionics_telepathy` (main's game FAIL 1/3, this build PASS 3/3; build/prove.json).
