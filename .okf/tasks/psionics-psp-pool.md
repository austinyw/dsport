---
type: task
title: 'Psionics: PSPs as a spendable pool (max, spend, refuse when short, regain)'
description: 'Give each PC and psionic creature a PSP maximum and a current value, spend the cost when a power is used, refuse a power the PSPs cannot pay for, and regain PSPs as DS1 does.'
status: draft
task_state: done
verify: [psionics_psp_pool]
priority: 4
size: M
depends_on: [/tasks/psionics-ds1-rules.md]
touches: [tools/pregens.py, tools/actors.py, gemrb/GUIScripts/darksun/DSPsionics.py, gemrb/GUIScripts/darksun/Game.py, tests/scenarios/psionics_psp_pool.json, .okf/gameplay/psionics.md]
tags: [ds1, rules, psionics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# Psionics: PSPs as a spendable pool (max, spend, refuse when short, regain)

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Goal
PSPs behave as in DS1, within GemRB's innate-SPL stand-in.

## Approach
- Store max and current PSPs where GUIScript and scripts can both read them (a LOCALS variable per actor, or a spare stat), set from the PC formula and `monsters.json` `psp`.
- Using a power checks and subtracts its cost (a casting hook or the power's own SPL effect running a script); a power that cannot be paid is refused with a feedback line.
- Regain per [psionics-ds1-rules](/tasks/psionics-ds1-rules.md) (rest, time or power 249).

## Done when
A scenario uses a power until the PSPs run out, sees the next use refused, rests (or waits) and uses it again; all scenarios pass.

## Result (2026-12-07)
- **Pool** `gemrb/GUIScripts/darksun/DSPsionics.py`, installed by `Game.EnterGame` (one 250 ms timer over the party): current PSPs in the PC's base `IE_XPVALUE` (saved; a party member never awards kill XP), packed with the last maximum so a rise adds to the current points; maximum by DS1's formula (Con/Int/Wis tables, a psionicist's 10 + Wis-per-level per level after the first, others 4 x level).
- **Cost** from DS1's power records (`tools/pregens.py` `psi_costs`: `3FB9:0000 + 8 x (id - 139)`, +1 cost, +2 maintenance; all 34 match the psionics page's table, asserted) into `DSPSION.2DA` `COST` / `MAINT`; Enhanced Strength (24 - Str) x 2; Domination 3 (its target's level is unknown to the timer). `DSPSPOOL.2DA` `NO_PSP` holds the strref of "Insufficient PSPs" (DS1's "Insufficient psps", DSUN.EXE file 0x48f72).
- **Spend / refuse / regain**: each power keeps one depleted sentinel copy plus one ready copy while the pool pays for it; a ready copy that turns depleted is a cast (cost charged); an unpaid power has no ready copy, so it cannot be cast; a rest (`Game::RestParty` -> `ChargeAllSpells`) readies the sentinel, which refills the pool. Why a sentinel and its one limit (a cast in the window while the sentinel's queued `RemoveSpellRES` waits goes uncharged): [DS1 psionics](/gameplay/psionics.md) "Port pool".
- **Proof**: scenario `psionics_psp_pool` (psionicist level 3, max 40 = 20 + 2 x 10; pool set to 14: Flesh Armor -> 6 and refused, Biofeedback -> 0 and all refused, a third `SpellRES` of Flesh Armor casts nothing, `RestParty()` -> 40/40, Flesh Armor -> 32). `--prove`: main's game FAIL (1/5 expects), this build PASS (5/5). DS1 `--all` 154/154, DS2 `--all --ds2` 27/27 (no reruns).
- Bug found on the way: an exception in `Install` aborted the rest of `EnterGame` (the harness did not start); `Install` now only starts the timer and `Tick` waits for an area.
- Follow-ups: [psionics-power-check-maintenance](/tasks/psionics-power-check-maintenance.md) (proposed); the monster pool is [creature-psionic-use](/tasks/creature-psionic-use.md)'s (note added: a monster's `IE_XPVALUE` is its kill XP).
