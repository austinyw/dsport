---
type: task
title: 'Difficulty: more of Hard and Hideous from smarter enemies'
description: 'The user wants the higher levels to be harder mainly through smarter enemy behaviour, not more HP. Propose further DSCOMBAT tactics beyond the six of difficulty-tactical-ai-build, each with its GemRB route and level, for the user to pick.'
status: draft
task_state: done
priority: 4
size: M
parent: difficulty-tactical-ai-build
depends_on: [/tasks/difficulty-tactical-ai-build.md]
touches: [.okf/tasks/difficulty-smarter-enemies-more.md]
tags: [difficulty, ai, ds1, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T20:00:00Z
---

# Difficulty: more of Hard and Hideous from smarter enemies

## Why
User (2026-12-11): "I want more of the difficulty to come from smarter enemies in later difficulties rather than just HP
sponge." The enemy HP and accuracy values stay as they are (`tools/difficulty.py` `LEVELS`, confirmed the same day), so
any further difficulty goes into behaviour.

[difficulty-tactical-ai-build](/tasks/difficulty-tactical-ai-build.md) already gates six tactics in `DSCOMBAT` (focus the
wounded and casters keep their distance on Hard and Hideous; the other four, retreat included, on Hideous only).

## Do
- Read what the six do today and what `DSCOMBAT` can already see (triggers GemRB offers: `HPPercentLT`, `See`,
  `NearestEnemyOf`, `Class`, `StateCheck`, spell and item checks, `Range`).
- Propose more tactics in the proposal format (name, description, justification, GemRB route, level: Hard and Hideous or
  Hideous only), for example: target the party's caster or healer first, use healing items/spells on a hurt ally,
  coordinated pulls (wait out of sight until the party comes), flank instead of queueing in a corridor, interrupt casters,
  pick spells by the target's saves, avoid friendly fire with area spells, morale (break and regroup) at Hard.
  Say for each whether DS1 or DS2 (or the 2e books) show it, or whether it is a new port behaviour.
- Set needs-user with the list; the user picks; the build is a follow-up task.
- Note for the build: `bout_pacing` and the AI scenarios must keep passing at Balanced (behaviour there unchanged).

## Done when
The list is in this task and the user has picked; a build task exists for the picked tactics.

## Findings (2026-12-11)
What `DSCOMBAT` does today (`tools/dscombat.py`, both games unless noted):
- **All levels**: target = nearest enemy; spells by DS weighted roll once a round (`DSCASTRD`); area spells only with
  none of the caster's own side near the target (`area_conds`: friendly-fire avoidance already exists at every level,
  so it is not on the menu below); DS1 psionics drawn at random; DS1 `DSFLEE` for record mind 1; DS2 heals a hurt
  ally or itself first (`heal_blocks`, DS2's own rule) and fights only with the party in sight (`PARTY_GATE`).
- **Hard and Hideous** (`DifficultyGT(3)`): 1 focus an enemy below 35 % (`picked_targets`, 5 nearest via `Detect` +
  `HPPercentLT`); 3 step back before a non-touch cast (`step_blocks`, `RunAwayFrom`).
- **Hideous** (`Difficulty(5)`): 2 go for casters (`LevelInClassGT`, within `CASTER_REACH`); 4 retreat once below
  25 % (`retreat_blocks`); 5 aim area spells at a cluster (`aimed_cast_blocks`); 6 heaviest spell, no roll.
- GemRB 0.9.5 (ship tree `core/GameScript/GameScript.cpp` table, grepped 2026-12-11) has the pieces the menu needs:
  triggers `SpellCast`, `SpellCastPriest`, `SpellCastInnate`, `AttackedBy`, `HitBy`, `Heard`, `StateCheck`,
  `HasItem`, `IsWeaponRanged`, `TargetUnreachable`, `NumCreatureVsParty`; actions `Shout`, `GlobalShout`, `Help`,
  `ProtectObject`, `UseItem`, `Hide`, `SaveLocation`/`MoveToSavedLocation`, `GroupAttack`, `AttackReevaluate`;
  objects `LastHeardBy`, `LastAttackerOf`, `LastTargetedBy`, `WorstAC`, `WeakestOf`, `MostDamagedOf`,
  `NearestEnemyOfType`, `NearestMyGroupOfType`, `FarthestEnemyOf`. How each behaves in 0.9.5 is not yet checked
  (the build task checks each it uses in the ship tree; `WeakestOf`/`MostDamagedOf` scope is still open from the
  parent).
- Originals: DS1 targets the nearest and has no morale (parent's findings, `ds-vs-gemrb.md` "Morale"); DS2's only
  extra AI rule found so far is the ally heal. So unless a line below says otherwise, each tactic is **new port
  behaviour**, not a DS1/DS2 rule. Not checked: whether DS1/DS2 monster records carry usable consumables (decides 9).

## Proposed menu (the user picks; H = Hard and Hideous, X = Hideous only)
Each tactic is a `Difficulty`-gated DSCOMBAT block in DS1 and DS2, like the six; Easy/Balanced unchanged.

| # | Name | Description | Justification | GemRB route | Level |
|---|------|-------------|---------------|-------------|-------|
| 7 | Interrupt casters | When an enemy in sight starts a spell, a melee monster within a few metres attacks that caster, and a caster with a quick spell casts at it, instead of its own nearest target. | Hurts the party's main power (spells) by play, not numbers; a hit during the cast spoils it in GemRB's 2e rules (to confirm in 0.9.5). | `SpellCast(NthNearestEnemyOf, 0)` / `SpellCastPriest` per Nth enemy + `Range`, then `Attack`/`SpellRES` at that enemy; one block per Nth (no target variable, see the parent's stall pitfall). | H |
| 8 | Call for help | The first monster of a group to see the party shouts; allies within earshot that cannot see the party yet move to it and join. | Stops the party pulling a room one monster at a time; groups fight as groups. | `Shout(n)` once per fight (LOCALS flag) on first `See`; others `Heard([ANYONE],n)` → `MoveToObject(LastHeardBy(Myself))`; Shout range is GemRB's fixed hearing radius. | H |
| 9 | Drink a potion / use a heal item | A monster below 35 % with a healing item uses it instead of attacking, once. | The party does it; at Hideous enemies should too. Only matters if monsters carry such items (unchecked). | `HasItem("<res>",Myself)` + `HPPercentLT(Myself,35)` → `UseItem("<res>",Myself)`; item list from `tools/items.py`. | X |
| 10 | Finish the helpless | Attack or cast at an enemy that is held, asleep, stunned or paralysed before any other target. | Turns the party's bad saves into real danger; follows from 1 (focus the wounded). | `StateCheck(NthNearestEnemyOf,STATE_HELPLESS)` (or the sleeping/held bits) per Nth enemy, ahead of tactic 1. | X |
| 11 | Archers keep range | A monster with a ranged weapon equipped steps back when an enemy is within 2 m, then shoots. | Tactic 3 for bows and slings; otherwise archers stand and trade blows at melee range. | `IsWeaponRanged(Myself)` + `Range(NearestEnemyOf(Myself),STEP_RANGE)` → the `step_blocks` pattern (`RunAwayFrom`, a LOCALS timer). | H |
| 12 | Guard the caster | A melee monster with a caster of its own side nearby moves to stand by that caster and attacks whoever closes on it. | Makes the party work through a front line to reach enemy casters, as the party itself does. | `NearestMyGroupOfType` or Nth-nearest ally + `LevelInClassGT` (as 2), then `ProtectObject(<ally>,range)` or attack `NearestEnemyOf(<ally>)` via `NextTriggerObject`. | X |
| 13 | Skip wasted spells | Do not cast a spell the target cannot suffer: no Hold/Sleep/Charm at an enemy already held/asleep/charmed, no buff already active on itself. | The DS roll today can waste a round; a smart caster does not. Cheap to add to the cast blocks. | Extra `!StateCheck(<target>,<state>)` on the disabling spells' cast blocks; buffs check the effect via `CheckStat` / `HasBounceEffects`-like stats (per spell, listed in the build). | H |
| 14 | Spread out on the party | Melee monsters whose nearest enemy already has two of their side next to it go for the next enemy instead of queueing behind. | Corridors and choke points stop being a free win; the whole front rank is pressed. | `Range(<foes side> nearest to that enemy,…)` with `NextTriggerObject` (the `aimed_cast_blocks` pattern) counting 2 allies in reach, then attack `SecondNearestEnemyOf`. Needs a check that the count is reliable. | X |
| 15 | Morale: break and regroup | When half of a group falls (or its leader), the rest who are hurt flee for a few seconds and come back, once per fight. | 2e DMG morale rules (page not checked here); makes fights shift. It can make fights easier (enemies leave), so it fits better as flavour than difficulty. | `Die()` of a group member increments an area GLOBAL; `GlobalGT` + `HPPercentLT(Myself,50)` → the `retreat_blocks` pattern. | X (or leave out) |

Not proposed: avoid friendly fire (already at every level, `area_conds`); coordinated pulls by waiting out of sight
(needs per-map placement of hide points, not a script rule; better as hand-made ambushes in specific areas if wanted).

## Questions for the user
1. Which of 7-15 do you want, and at which level (H or X as proposed, or another)?
2. 15 (morale) makes enemies leave the fight: include it (at which level) or leave it out?
3. Both games, as with the first six?

## User's answer (2026-12-12)
"7-14 looks good. not 15, since that's not how the other games work. for 9, a future task should be to give some
enemies fruit (potions) for hideous difficulty."
- Build 7-14 at the levels proposed in the menu (7, 8, 11, 13 Hard and Hideous; 9, 10, 12, 14 Hideous only).
- 15 (morale) is out: neither DS1 nor DS2 has enemies that break and regroup.
- 9 needs enemies that carry healing items; the follow-up
  [difficulty-hideous-enemy-fruit](/tasks/difficulty-hideous-enemy-fruit.md) gives some enemies fruit at Hideous.
- Question 3 was not answered; the build keeps the menu's default, both games (as for the first six).

## Build note
`bout_pacing` and the AI scenarios (`creature_spell_pick`, `creature_spell_area_aim`, `ds2_ai_heal_ally`,
`difficulty_tactics`, `ds2_difficulty_tactics`) must keep passing at Balanced; behaviour there stays as it is. The
build is [difficulty-smarter-enemies-more-build](/tasks/difficulty-smarter-enemies-more-build.md).
