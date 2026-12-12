---
type: task
title: 'Monster psionic attacks: pass the kept check roll to the psionic defence'
description: 'A monster''s psionic-element attack counts its kept roll as 19 in the psionic defence, because its d20 (LOCALS DSPSR) cannot reach the SPL; passing it by ChangeStat in the GENERAL check script stalled the check.'
status: draft
task_state: proposed
parent: psionics-psionic-defence
priority: 6
size: S
depends_on: [/tasks/psionics-psionic-defence.md]
touches: [tools/dscombat.py, gemrb/override/instant.ids, tests/scenarios]
tags: [ds1, rules, psionics, ai]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# Monster psionic attacks: pass the kept check roll to the psionic defence

**Opened (agent, 2026-12-12):** found by [psionics-psionic-defence](/tasks/psionics-psionic-defence.md).

## Finding
The attack SPLs read the caster's kept roll R from SCRIPTINGSTATE8 (stat 163; [DS1 psionics](/gameplay/psionics.md) "Port psionic defence"). DSPsionics.py writes a PC's; a monster's stays 0, read as 19, so its attack lands always unless the target's defence is over 19. A monster's real roll is LOCALS `DSPSR` (`dscombat.psi_blocks`).
Tried (2026-12-12): 19 blocks `Global("DSPSR","LOCALS",r)` → `ChangeStat(Myself,163,r,0)` + `Continue()` first in `dscombat.psi_check_blocks`. `ChangeStat` is not in the port's `gemrb/override/instant.ids`, so it is queued and the SetGlobals behind it wait (gemrb-facts.md "Does an instant action in a Continue() block..."): `creature_psionic_psurlon` (no uses) and `creature_psionic_check_range` (no fails) failed. Reverted.

## Why
DS1 compares the defence with the attacker's own roll: a low monster roll is resisted more often.

## Do
- Pick a route that does not queue in the check script: `ChangeStat` added to `instant.ids` (check the translator's animation-toggle `ChangeStat` uses still behave), or `ChangeStat` in each attack power's use block per roll value (before `SpellNoDecRES`, already queued).
- Scenario: a monster with a forced low roll is resisted by a high-defence party member; rerun the creature_psionic_* scenarios.

## Done when
A monster's attack meets the defence with its own roll, and the creature_psionic_* scenarios pass.
