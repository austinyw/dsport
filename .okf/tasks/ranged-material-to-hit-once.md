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
A ranged shot's to-hit matches DSUN's in both games, with a scenario check.

**Result (agent, 2026-12-12):** DSUN takes a shot's to-hit from the launcher only. DS2 ovr4 file 0x5C6FA reads the attack item from `[bp-0x18]`, which 0x5D73B picks as an equipped hand item whose base-type range ('ALL ' 4 +6) is > 1 for a missile attack (== 1 for melee). It adds that item's enchantment + material to-hit (0x98:0x3B1). The ammo, found by 0x5D3BA (the equipped record with +0x13 == 1), only raises the magic level `[bp-0xc]` (compared at 0x5C86D). DS1 612E:1359 does the same: 612E:234A checks IT1R range (+10) and 612E:1FCF finds the ammo. `items.py` now gives ammo headers (placement 11) a to-hit of 0 and no opcode 54, so DS2's wooden Arrow DI00701 lost its -3 and the wooden Bow DI00700 keeps its -3. DS1 ammo has no weapon header at all, so nothing changed there. Scenarios: `ds2_ranged_to_hit_launcher` checks the Arrow ITM (THAC0 0, no opcode 54; on main it had opcode 54 -3) and the Bow (opcode 54 -3), and that a Bow shot is -3 once (Generic +3 over the +1 Longsword, Weapon 0). `ranged_to_hit_launcher` guards that DS1 Arrows and +1 Arrows carry no to-hit. A Bow + Arrows shot could not be measured: launcher headers have no arrow/bullet qualifier, so GemRB never equips the arrows, and with arrows in the quiver `GetCombatDetails` reads a fist (1d4, melee Ability). Filed as [launcher-ammo-qualifier](/tasks/launcher-ammo-qualifier.md) (proposed, priority 2).
