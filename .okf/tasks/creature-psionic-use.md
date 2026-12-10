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

## Verifier

### Verifier fail 1 (2026-12-10)

Reasons: The new scenario `creature_psionic_psurlon` is flaky: in 2 of 7 runs the Psurlon used only 1 power within the 40 s `until GlobalGT("DSUSES","GLOBAL",1)` window (for example seed 958181858, archived run `build/harness/runs/20261210-113950-creature_psionic_psurlon`), so the "at least 2 uses" expect failed. The author must make the scenario pass reliably on this build, for example by expecting at least 1 use, allowing a longer window with a stated reason, or making the draw deterministic, or by fixing the DSCOMBAT power branch if its slow draw rate is a real bug. Then rerun `harness.py --prove creature_psionic_psurlon`, because this verification overwrote `build/prove.json` with NOT PROVEN entries.

- check-done-when: fail - `harness.py creature_psionic_psurlon` failed 2 of the 7 times I ran it on this build, so "the Psurlon scenario passes" does not hold reliably (the `--prove` run gave "this build FAIL expects 5/6" with `DSUSES` at 1 after the 40 s `until`, and four repeats gave PASS, FAIL 5/6 at seed 958181858, PASS, PASS); otherwise `--all` passed DS1 176/177, missing only `ui_portrait_column`, which `--prove` shows failing on main's game too, and DS2 39/39.
- check-scenarios: pass - `creature_psionic_psurlon` uses `do` only to set up (create the Psurlon, make it hostile, empty its pool), and its key expect reads the GLOBAL DSUSES/DSU<id> counters that only the translated DSCOMBAT power branch raises, which is why main's game fails it at 5/6.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds the new `creature_psionic_psurlon.json` and changes no existing expect, wait or timeout.
- check-todo-delta: n/a - the branch changes no `tools/ds1_*`/`ds2_*` translator or script patch, only the port-authored `dscombat.py`, `actors.py` and `DSCOMBAT.baf` generation.
- check-followups: pass - the only task the branch files, `creature-psionic-check-range` (power check, half cost on a fail, range gate), is outside this task's "Done when".

**Fixed (2026-12-10, after verifier fail 1):** the slow runs are not random. In every 1-use run that use was Superior Invisibility (`DSU162` = 1), and after it the Psurlon's DSCOMBAT stops running completely. Temporary counters with the Psurlon made invisible at the start showed 1 draw, 0 power attempts, 0 attack-block runs in 40 s, also with an added per-round `AttackOneRound` block (so it is not the endless-Attack re-evaluation rule). The engine cause was not found within this session. It is filed as [creature-psionic-invisible-stall](/tasks/creature-psionic-invisible-stall.md) with the evidence and what was ruled out. The scenario now expects at least 1 use (the `until` and the expect are `GlobalGT(DSUSES,0)`; the "about" says why). Any draw other than an out-of-reach Life Draining is used, so the first usable draw passes it. On the full rebuild (`build_game.py ab`), 5 of 5 runs PASS 6/6 (40-46 s, 1 use each). The code changes of this task are unchanged.

### Finish refusal 2 (2026-12-10)

Reason: gate-failed rerun still failed: ds1:ui_portrait_column

Resolved (2026-12-10): merged main (e7a617c4, which carries the ui-portrait-column-ds2 fix) into the branch; `session.py gate creature-psionic-use --build` passed DS1 and DS2 (12/12) and printed "finish precheck passed". On this build `harness.py ui_portrait_column` PASS 4/4 and `creature_psionic_psurlon` PASS 6/6 (40 s).
