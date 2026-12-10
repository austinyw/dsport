---
type: task
title: 'Creatures with a psionic set use their powers in combat'
description: 'DS1 monsters with a psionic set (+0x46: Psurlons, Screamer Beetle, Blind One, ...) get the sets powers and PSPs, and DSCOMBAT picks a power by the sets weighted list as DS does.'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/psionics-psp-pool.md, /tasks/psionics-effects-psychokinesis.md, /tasks/psionics-effects-psychometabolism.md, /tasks/psionics-effects-telepathy.md]
touches: [tools/actors.py, tools/dscombat.py, gemrb/baf/DSCOMBAT.baf, tests/scenarios]
tags: [ds1, combat, psionics]
verify: [creature_psionic_psurlon]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# Creatures with a psionic set use their powers in combat

**Opened (user, 2026-12-05):** split from the epic [creature-psionic-sets](/tasks/creature-psionic-sets.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Goal
A creature with a psionic set uses its powers like DS: the set's 10 bytes are the AI's weighted pick list ([Creature spell and psionic sets](/gameplay/creature-spell-sets.md)).

## Do
- Give each such CRE its set's powers (innate) and its `monsters.json` PSPs.
- DSCOMBAT: a power branch alongside the spell branch, weighted by the set, paid from the PSP pool.
- Scenario: a Psurlon uses a power on the party; the expect reads a game-set result.

## Note from psionics-psp-pool (2026-12-07)
The PC pool (`DSPsionics.py`, [DS1 psionics](/gameplay/psionics.md) "Port pool") keeps the current points in base `IE_XPVALUE`, which works only for party members: a monster's `IE_XPVALUE` is the XP its death awards. A monster's pool needs other storage (an actor LOCALS variable its DSCOMBAT script reads and decrements fits, since only scripts spend it); `DSPsionics` walks the party only.

## Done when
The Psurlon scenario passes; all scenarios pass.

**Result (2026-12-10):** The 22 DS1 monsters with a psionic set and PSP know their set's powers (one innate memorised copy each, `creature_spells.psionic_powers`; table `PSI_SETS` checked against DSUN.EXE `37F0:001C`) and run a GENERAL-slot init script `DSPI<set><psp>` (13 scripts, `actors.ActorBuilder.psi_script`; e.g. D1C00163 Psurlon: `DSPI8200`) that sets LOCALS `DSPSET` and the pool `DSPSP` (LOCALS, not `IE_XPVALUE`, per the psionics-psp-pool note). DS1 `DSCOMBAT` (`dscombat.psi_blocks`): once a round, with no set spell memorised (DS tries spells first), it draws one of the set's 10 slots (repeats = weights) and uses that power with `SpellNoDecRES` at the nearest enemy (self powers on itself, Life Draining only in reach) if `DSPSP` pays the cost (`PSI_COST` = `pregens.psi_costs`, Enhanced Strength by Str, Domination by the target's level), then pays and counts GLOBAL `DSU<id>` / `DSUSES`. `dscombat.py --selftest` checks the costs, sets and each power's slot values; `creature_spells.py --selftest` the table. Scenario `creature_psionic_psurlon` PASS 6/6 (47 s): uses {Id Insinuation 165: 1, Inertial Barrier 144: 1} in 15 s, none outside set 8; with the pool set to 0, 0 uses in 25 s. `harness.py --prove creature_psionic_psurlon`: main's game FAIL (5/6), this build PASS. `session.py gate --build`: DS1 and DS2 suites passed (DS2 12/12). Not ported (follow-up [creature-psionic-check-range](/tasks/creature-psionic-check-range.md)): the power check, half cost on a fail, the range test. Docs: psionics.md "Monster use (AI)", creature-spell-sets.md.

## Finish

### Finish refusal 1 (2026-12-10)

Reason: gate-failed rerun still failed: ds1:ui_portrait_column, ds1:walk_jog_toggle, ds2:ds2_exit_d2rg01

Resolved (2026-12-10): merged main (71cf7238) into the branch, rebuilt; `session.py gate creature-psionic-use --build` passed DS1 16/16 and DS2 12/12 , "finish precheck passed". The three refused scenarios are not in this task's gate set; `harness.py --prove` on them: ds2_exit_d2rg01 PASS on main's game and this build (earlier failure was flaky), ui_portrait_column FAIL on main's game and this build (pre-existing, tracked by [ui-portrait-column-double-click](/tasks/ui-portrait-column-double-click.md)); walk_jog_toggle PASS on this build.
