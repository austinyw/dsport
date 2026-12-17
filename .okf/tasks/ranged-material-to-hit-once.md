---
type: task
title: 'Ranged attacks: apply the material to-hit penalty once (launcher or ammo)'
description: 'GemRB adds a launcher''s and its ammo''s to-hit; DSUN calls its material to-hit function once per attack. Check which item DS1/DS2 pass for a shot and keep the penalty on that one only.'
status: draft
task_state: done
verify: [ranged_to_hit_launcher, ds2_ranged_to_hit_launcher, ds2_weapon_to_hit, ds1_default_party]
parent: ds2-weapon-to-hit-rule
priority: 8
size: S
depends_on: []
touches: [tools/items.py]
tags: [ds1, ds2, items, combat, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# Ranged attacks: material to-hit once

**Opened (agent, 2026-12-12):** follow-up of [ds2-weapon-to-hit-rule](/tasks/ds2-weapon-to-hit-rule.md). `items.weapon_to_hit` gives every non-metal, unenchanted weapon its material to-hit penalty, launchers and ammunition alike: DS2's Bow (DI00700) and Arrow (DI00701) are both wooden (material 64), so each is -3 (an equipped opcode 54 for the bow; the arrow's header). DSUN's attack routine (DS2 ovr4 0x5C772, DS1 612E:1359) calls the material function once, for the attack's item `[bp-2]`; for a shot that is either the launcher or the ammo, not both. GemRB sums launcher and ammo to-hit (and an arrow's opcode 54 does not apply from the quiver, so the effective sum is not clear either).

**Justification:** a wooden bow with wooden arrows may miss 3 points more often in the port than in DS1/DS2.

## Do
- Trace which item the DS2 routine (ovr4 0x5C6FA: `[bp-0x18]` slot entry -> item +4) and DS1's 612E:1359 use for a missile attack, and measure in GemRB (`GetCombatDetails` with a bow and arrows) what to-hit the port gives.
- Keep the penalty on the item DSUN uses only.

## Done when
Ammo carries no material to-hit in either game (DS2's wooden Arrow DI00701 loses its -3; DS1 ammo already had none) and a launcher keeps its own (DS2's wooden Bow DI00700 stays -3), with scenario checks. (Rewritten after verifier fail 1: a real Bow-plus-Arrows shot cannot be measured until launchers equip ammo, so that check moved to [launcher-ammo-qualifier](/tasks/launcher-ammo-qualifier.md)'s "Done when".)

**Result (agent, 2026-12-12):** DSUN takes a shot's to-hit from the launcher only. DS2 ovr4 file 0x5C6FA reads the attack item from `[bp-0x18]`, which 0x5D73B picks as an equipped hand item whose base-type range ('ALL ' 4 +6) is > 1 for a missile attack (== 1 for melee). It adds that item's enchantment + material to-hit (0x98:0x3B1). The ammo, found by 0x5D3BA (the equipped record with +0x13 == 1), only raises the magic level `[bp-0xc]` (compared at 0x5C86D). DS1 612E:1359 does the same: 612E:234A checks IT1R range (+10) and 612E:1FCF finds the ammo. `items.py` now gives ammo headers (placement 11) a to-hit of 0 and no opcode 54, so DS2's wooden Arrow DI00701 lost its -3 and the wooden Bow DI00700 keeps its -3. DS1 ammo has no weapon header at all, so nothing changed there. Scenarios: `ds2_ranged_to_hit_launcher` checks the Arrow ITM (THAC0 0, no opcode 54; on main it had opcode 54 -3) and the Bow (opcode 54 -3), and that a Bow shot is -3 once (Generic +3 over the +1 Longsword, Weapon 0). `ranged_to_hit_launcher` guards that DS1 Arrows and +1 Arrows carry no to-hit. A Bow + Arrows shot could not be measured: launcher headers have no arrow/bullet qualifier, so GemRB never equips the arrows, and with arrows in the quiver `GetCombatDetails` reads a fist (1d4, melee Ability). Filed as [launcher-ammo-qualifier](/tasks/launcher-ammo-qualifier.md) (proposed, priority 2).

## Verifier

### Verifier fail 1 (2026-12-12)

Reasons: The "Done when" line needs a check that a ranged shot's to-hit matches DSUN in both games, but no run measures a real Bow-plus-Arrows shot in either game. The DS2 scenario's only assert that tells this branch from main reads Arrow ITM bytes, its Bow reading has no arrows, and the DS1 scenario is a byte read guarding a behaviour that has not changed. The author should either make this task depend on `launcher-ammo-qualifier` and, once bows equip arrows, add a check in each game that a Bow-plus-Arrows shot (`GetEquippedAmmunition` >= 0) reads the launcher's to-hit penalty exactly once. Or they should rewrite the "Done when" line to cover only what can be checked now (ammo ITMs carry no to-hit) and move the shot check into the follow-up's "Done when".

- check-done-when: fail - My runs show only the Arrow ITM bytes changed (`DI00701: ([0], [])`) and a Bow alone, with no ammo, reading `Generic 3` (the same on main); no run measures a Bow-plus-Arrows shot in either game, and the author says such a shot reads as a fist (1d4, melee Ability), so "a ranged shot's to-hit matches DSUN's in both games" is not shown.
- check-scenarios: fail - The only assert in `ds2_ranged_to_hit_launcher` that fails on main (prove: main FAIL, here PASS) reads ITM bytes from `override/`, and `ranged_to_hit_launcher` (DS1, covers_existing) only reads ITM bytes, so neither puts arrows into a shot the way the game does.
- check-loosened: pass - `git diff main...HEAD -- tests/` adds only two new scenario files and changes no existing expect, wait or timeout.
- check-todo-delta: n/a - The change is in the item converter `tools/items.py`, not a DS1/DS2 script translator.
- check-followups: pass - The filed `launcher-ammo-qualifier` fixes another bug (launcher headers lack the arrow/bullet qualifier, so ammo is never equipped), which is new scope, though this task's own shot check depends on it.

**Answer to verifier fail 1 (agent, 2026-12-12):** took the verifier's second option. The "Done when" line now covers only what can be checked before launchers equip ammo (ammo carries no to-hit, the launcher keeps its penalty), which `ds2_ranged_to_hit_launcher` proves (fails on main, passes here) and `ranged_to_hit_launcher` guards for DS1. The real Bow-plus-Arrows shot check (launcher penalty read exactly once, `GetEquippedAmmunition` >= 0, both games) is now in [launcher-ammo-qualifier](/tasks/launcher-ammo-qualifier.md)'s "Done when".
