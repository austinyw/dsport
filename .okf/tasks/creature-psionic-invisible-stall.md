---
type: task
title: 'Monster psionics: a monster stops using powers after its own Superior Invisibility'
description: 'Once a DS1 monster casts Superior Invisibility (162) on itself, its DSCOMBAT never draws or attacks again in GemRB; find why and make it keep fighting and using powers.'
status: draft
task_state: proposed
parent: creature-psionic-use
priority: 5
size: M
touches: [tools/dscombat.py, gemrb/baf/DSCOMBAT.baf, tools/spells.py, tests/scenarios]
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
