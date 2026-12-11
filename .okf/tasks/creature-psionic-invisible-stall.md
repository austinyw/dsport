---
type: task
title: 'Monster psionics: a monster stops using powers after its own Superior Invisibility'
description: 'Once a DS1 monster casts Superior Invisibility (162) on itself, its DSCOMBAT never draws or attacks again in GemRB; find why and make it keep fighting and using powers.'
status: draft
task_state: done
parent: creature-psionic-use
priority: 5
size: M
verify: [creature_psionic_invisible, creature_psionic_psurlon]
touches: [tools/dscombat.py, gemrb/baf/DSCOMBAT.baf, gemrb/baf_ds2/DSCOMBAT.baf, tests/scenarios]
tags: [ds1, combat, psionics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T14:30:00Z
---

# Monster psionics: a monster stops using powers after its own Superior Invisibility

**Found by** [creature-psionic-use](/tasks/creature-psionic-use.md) (verifier fail 1, 2026-12-10).

## What was seen
- `creature_psionic_psurlon` (Psurlon D1C00163, set 8) failed 2 of 7 verifier runs and 1 of 4 of mine with exactly 1 use in 40 s, and in every failing run that 1 use was Superior Invisibility (`DSU162` = 1). The passing runs never drew 162 first.
- Temporary counters in DSCOMBAT (not committed), with the Psurlon made invisible at the start by `ActionOverride("DS163",SpellNoDecRES("DSPS162",Myself))`: in 40 s the draw block fired once (`DSPDRAW` 1, the draw before the cast), no power block started (`DSPTRY` 0), and neither the final `Attack(NearestEnemyOf(Myself))` block (counter before the Attack, `DSPGEN` 0) nor an added per-round `AttackOneRound` block (`DSPATK` 0) ever ran. So the actor's DSCOMBAT stops running altogether once it is invisible, not only the draw. Its run.log still shows ~266 `backstab.2da` lookups (someone's attack with an invisible party in it; not identified).
- Ruled out by reading GemRB source (ship tree): `Actor::IsInvisibleTo` (only the target's state), `GSUtils.cpp` SpellCore's target-visibility check (`Sender != tar`), `Scriptable::TickScripting` (no invisibility test), `Map.cpp` actor priority (fog `IsVisible(Pos)`, not the invisible state). Not yet read: the `Map.cpp:1303-1324` draw loop (`UpdateDrawingState` / `HibernateIfAble` for an actor that is not drawn), and whether the dummy video of the headless harness matters.

## Do
- Find why an invisible non-party actor's scripts stop (start at `HibernateIfAble` and the draw loop above; try `--video hidden`).
- Fix it in the port if it is our data (162's SPL, `spells.py` `buff(20, HOUR)`), or file an upstream task if GemRB does it on stock games too (check a BG2 mage that casts Improved Invisibility on itself).
- Then restore `creature_psionic_psurlon`'s "at least 2 uses" (it expects 1 because of this) or add a scenario that starts with the Psurlon invisible and expects uses.

## Done when
A monster that made itself invisible goes on drawing and using powers and attacking; the scenario for it passes.

## Result (2026-12-11)
**Result:** cause found and fixed in the port: GemRB's `See()` passes `GA_NO_HIDDEN` (`Triggers.cpp` `GameScript::See`, `SeeCore` flags 4) to the object resolution, and the `Myself` filter (`Objects.cpp:56`) adds the sender with those flags through `Actor::ValidTarget`, whose `IsInvisibleTo(nullptr)` is true for an invisible actor. So an invisible creature has no `Myself` inside `See()`, and every DSCOMBAT block (all gated by `See(NearestEnemyOf(Myself))`) was false. The script itself kept running: the draw-loop / `HibernateIfAble` lead was wrong.
- Probe (override-slot script with one counter block per trigger, Psurlon with pool 0, 5 s after `SpellNoDecRES("DSPS162",Myself)`): `True()` 5, `Exists(Myself)` 5, `Exists(NearestEnemyOf(Myself))` 5, `See([PC])` 5, `See(Player1)` 5, `Detect(NearestEnemyOf(Myself))` 5, `See(NearestEnemyOf(Myself))` **0** (1 per pass before the invisibility).
- Fix: `tools/dscombat.py` `SEE_ENEMY = 'Detect(NearestEnemyOf(Myself))'` replaces all 89 `See(NearestEnemyOf(Myself))` in DS1's and DS2's DSCOMBAT. `Detect` is the same test without `GA_NO_HIDDEN`; `NearestEnemyOf` already skips enemies invisible or sanctuaried to the creature (`DoObjectChecks`), so a visible creature behaves as before. `dscombat.py --selftest` ok. No SPL change (162 stays `buff(20, HOUR)`).
- New scenario `creature_psionic_invisible` (the Psurlon makes itself invisible, then must use 2 powers in 40 s): 2/2 PASS (2 uses in about 20 s). `creature_psionic_psurlon` expects at least 2 uses again: 4/4 PASS. Its phase 2 now waits a round after emptying the pool: one of 4 runs before that counted 1 use after `SetGlobal DSPSP 0`, a use already queued (`HandleActionOverride` only releases the current action and appends the override after the queued counters).
- Upstream: likely the same on stock games (any BG script `See(NearestEnemyOf(Myself))` on an invisible caster); the port does not need it (workaround above), so it is only proposed: [upstream-see-myself-invisible](/tasks/upstream-see-myself-invisible.md).
