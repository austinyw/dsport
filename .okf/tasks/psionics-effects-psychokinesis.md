---
type: task
title: 'Psionics: give the Psychokinesis powers their DS1 effects'
description: 'The Psychokinesis powers in DSPSION.2DA are stub SPLs with no effect. Give each its DS1 effect (damage, condition, duration, range, area) from the catalogue and psionics-ds1-rules.'
status: draft
task_state: done
verify: [psionics_psychokinesis]
priority: 4
size: M
depends_on: [/tasks/psionics-ds1-rules.md]
touches: [tools/pregens.py, tools/spells.py, tools/build_game.py, tests/scenarios]
tags: [ds1, rules, psionics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# Psionics: give the Psychokinesis powers their DS1 effects

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Goal
Every Psychokinesis power (discipline column of `DSPSION.2DA`) does what it does in DS1.

## Context
Sources: `ref/opends/docs/catalogues/spell-catalogue-ds1.md` (SPIN 139-172, type P: range, duration, area, damage word, effect code), [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), [Character rules](/gameplay/character-rules.md) (the `DSPS139-172.SPL` stubs and `DSPSION.2DA`, chargen psionics). Port decision: psionics are faked with innate SPLs and variables ([Port decisions](/decisions/port-decisions.md)).
- The creature spell SPLs in `tools/spells.py` (`dmg`, `cond`, area shapes, per-level range) are the model to follow.

## Do
- Write the effects into the `DSPSnnn.SPL` files (move them from `pregens.py` stubs to the `spells.py` machinery if that is simpler), with DS1's range, duration and area.
- One scenario casts a representative damage power and a representative condition power of the discipline on a creature and checks the game-set result (HP, state).

## Done when
No Psychokinesis power is a no-effect stub, the scenario passes, and the psionics concept lists each power's port effect.

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: the verifier passed it, but session.py finish refused: psionics-effects-psychokinesis: ds2: flaky (passed only on rerun): ds2_allegiance, ds2_death_give, ds2_journal_end psionics-effects-psychokinesis: merge refused (nothing merged), the suite gate (finish-suite-gate): task psionics-effects-psychokinesis has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - My build's `DSPS139`–`DSPS144` all carry effects (opcodes 12/12/12/12/5/0, `DSPS145` still a stub), `psionics_psychokinesis` printed `PASS expects 3/3` (Player2 HP 10->9), and `.okf/gameplay/psionics.md` "Port effects" lists 139–144 each with its port effect.
- check-scenarios: pass - The new scenario casts `DSPS141` and `DSPS143` with `ForceSpellRES` (no player menu exists yet) and checks HP loss of 1–6, the DS1 visual and sound in the log, and the charm state, all set by the game; the only value it sets is Player3's save, which is not what it checks.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds `tests/scenarios/psionics_psychokinesis.json`, with no existing scenario changed.
- check-todo-delta: n/a - This is a spell/SPL data task, not a `ds1_*`/`ds2_*` script translator task.
- check-followups: pass - The new `psionics-pk-detonate-break-missile-stop.md` covers Detonate's item break and Inertial Barrier's full missile stop, which go beyond this task's "Done when" (no stubs, scenario passes, concept lists effects) and are written up as approximations in the concept.
