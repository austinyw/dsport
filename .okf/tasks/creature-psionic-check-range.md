---
type: task
title: 'Monster psionics: power check, half cost on a fail, and the range test'
description: 'DSCOMBAT pays a monster power in full and walks into range; DS rolls the power check (d20 <= score, rank 1; a fail pays half and does nothing) and uses the draw only if the target is already within the power range.'
status: draft
task_state: proposed
parent: creature-psionic-use
priority: 6
size: S
touches: [tools/dscombat.py, gemrb/baf/DSCOMBAT.baf, tests/scenarios]
tags: [ds1, combat, psionics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T07:00:00Z
---

# Monster psionics: power check, half cost on a fail, and the range test

**Proposed (agent, 2026-12-10)** by [creature-psionic-use](/tasks/creature-psionic-use.md).

## Why
[DS1 psionics](/gameplay/psionics.md) "Monster use (AI)": the port's `dscombat.psi_blocks` casts every drawn power the pool pays, in full, and `SpellNoDecRES` walks to the SPL range. DS (`6698:0280`, `6698:0CED`) rolls d20 against score = ability + modifier + rank − 1 (a monster's rank is 1; 20 fails, 1 succeeds): a fail pays half the cost and has no effect. And DS uses the draw only when the target is in line of sight and within the power's range (`8BEB:0850`), otherwise drops it. Monsters therefore use powers more often and from further away than in DS1.

## Do
- Per power in the sets, the score byte (ability + signed modifier) from the DS1 power records; in DSCOMBAT a roll block (`SetGlobalRandom` d20) and a check against the caster's ability (`CheckStat`), failing: pay half, no cast.
- Gate each cast block with `Range(NearestEnemyOf(Myself), n)` for the power's range (search-map cells, like `TOUCH_RANGE`).
- Scenario: a Psurlon far beyond Psychic Crush's range draws nothing usable; failed checks pay half (pool readout).

## Done when
The scenario passes; all scenarios pass.
