---
type: task
title: 'Combat: a natural 20 hits but does not double damage (DS1)'
description: 'In DS1 a natural 20 always hits and a natural 1 always misses, with no damage doubling. GemRB doubles the damage on a natural 20.'
status: draft
task_state: done
verify: [crit_no_double]
priority: 4
size: S
parent: rules-ds-vs-bg2-audit
depends_on: []
touches: [gemrb/override/itemdata.2da, tests/scenarios, .okf/gameplay/character-rules.md, .okf/decisions/ds-vs-gemrb.md, .okf/tasks/rules-lethality-pass.md]
tags: [rules, combat, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T18:00:00Z
---

# Combat: a natural 20 hits but does not double damage (DS1)

**Opened (agent, 2026-12-05):** found by [rules-ds-vs-bg2-audit](/tasks/rules-ds-vs-bg2-audit.md); see the row in [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md).

## Sources
- opends `combat-flow.md` section 5 (`apply_hit`, DS1 file 0x5873a): `nat 20 -> hit (crit path); nat 1 -> miss`; damage is `roll_dice` (+ backstab). The `dmg*2` passed to `apply_damage` is halved inside (display parity), not a critical.
- [Character rules](/gameplay/character-rules.md), Luck: "A critical hit (natural 20) still doubles the damage."

## Do
Find how GemRB can turn off critical damage for every attacker (an option, a table, a crit-immunity effect on every creature, or an upstream option) and apply it. Tell [rules-lethality-pass](/tasks/rules-lethality-pass.md) the effect. Scenario: a forced natural 20 deals normal damage.

## What the 2e rules say (2026-12-06, for the user's decision)
- The tabletop library (`2e pdfs/`) has no Player's Handbook or DMG, only the Dark Sun books; they restate core rules only where Athas differs. None of them gives a critical-hit damage rule: the only "natural 20" rule found is for proficiency checks (Campaign Setting Revised and Expanded (`dark-sun-campaign-setting-revised-and-expanded`) p177: a natural 20 always fails).
- Core 2e (Player's Handbook ch. 9; from knowledge, not in the library): a natural 20 always hits and a natural 1 always misses; there is no damage doubling. Critical hits with extra effects are only an optional rule (DMG / Player's Option: Combat & Tactics).
- So 2e and DS1 agree: auto-hit on 20, no double damage. BG2's double damage is the CRPG's own rule.

## Decision (user, 2026-12-06)
No doubling: a natural 20 always hits (and a natural 1 always misses) with normal damage, as in DS1 and core 2e. Remove GemRB's critical double damage for the port.

## Checked in the Player's Handbook (`tsr-2101-player-s-handbook`) (2026-12-06)
p182: "No matter what number a character needs to hit, a roll of 20 is always considered a hit and a roll of 1 is always a miss, unless the DM rules otherwise." The book has no critical-damage rule. (The library's `dungeonmastersguide` is the 3rd-edition DMG, with threat ranges and multipliers: not a 2e source.)

## Result (2026-12-08)
New `gemrb/override/itemdata.2da`: every one of the 40 item types gets CRITMULTI 1 (FAILURE 0, CRITRANGE 20 and SKILL_PENALTY 0 are GemRB's defaults), so `Actor::ModifyWeaponDamage` multiplies a critical by 1 (`Interface::GetCriticalMultiplier`, ship `core/Interface.cpp:2928`; the default is 2 when the table is missing). A natural 20 still always hits and a natural 1 always misses (`Actor::PerformAttack`), and this applies to both games. Scenario `crit_no_double`: Player1 gets `IE_CRITICALHITBONUS` 20 (every attack a critical), Luck 40 (maxed dice) and STR 10, then hits Player2; the harness logs `Critical Hit` and the hit takes 4, a d4's maximum (doubled it would be 8). On main's game the scenario fails at its first check, `CriticalMultiplier` 2 (`--prove`). Unchanged and not checked here: the critical's combat-log line (`strings.2da` has no `CRITICALHIT` row, so its text is empty) and the screen shake (a user option).