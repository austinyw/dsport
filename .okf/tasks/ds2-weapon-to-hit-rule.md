---
type: task
title: 'DS2 weapon to-hit: trace DSUN''s rule (base-type bonus, material)'
description: 'DS1''s to-hit is the item bonus + a material penalty, without the IT1R damage bonus (ds1-material-to-hit). DS2''s ITMs still put base-type bonus + enchantment into the header to-hit and have no material penalty; check DS2''s DSUN.EXE and match it.'
status: draft
task_state: done
parent: ds1-material-to-hit
priority: 7
size: S
depends_on: []
touches: [tools/items.py, tests/scenarios/ds2_weapon_to_hit.json, .okf/conversion/item-conversion.md]
verify: [ds2_weapon_to_hit, ds2_new_game, ds1_default_party, creature_equipment]
tags: [ds2, items, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# DS2 weapon to-hit rule

**Opened (agent, 2026-12-11):** follow-up of [ds1-material-to-hit](/tasks/ds1-material-to-hit.md). In DS1, `612E:1359` starts to-hit from the item record's bonus (+0x14) and adds `6868:0411` (non-metal, no-bonus weapons: wooden -3, bone -1, stone/obsidian -2); the IT1R damage bonus (+0x0E) is damage only. `items.weapon_to_hit` now does that for DS1 but keeps DS2 at base-type bonus (`ALL ' 4` +10) + enchantment, and `material_damage` returns 0 for DS2, because DS2's rule was not traced.

**Justification:** DS2 has many non-metal weapons too; if its attack routine works like DS1's, DS2 weapons with a base-type bonus hit too often and non-metal ones miss no more than metal.

## Do
- Find DS2's "who hits" routine (DS1 `612E:1359`'s counterpart; `ref/opends/tools/ovr-map/syms/ds2.toml`, `ovr-map.py --disasm`) and its material functions, if any; note DS2's material byte table.
- Match `weapon_to_hit` / `material_damage` for DS2 (a negative to-hit already becomes an equipped opcode 54).

## Done when
DS2 weapon to-hit and damage follow DS2's DSUN.EXE, with the evidence here and a DS2 scenario check.

## Evidence (agent, 2026-12-12)
Read in `games/Dark Sun 2/DSUN.EXE` with `ndisasm -b16` at file offsets (found by searching both exes for DS1's `sub dx,3 / sub dx,2 / dec dx` jump-table tail; the DS1 match is file 0x5EB91, the DS2 one 0x1D463).
- **Material to-hit, file 0x1D401** (resident, cs base file 0x1D050, offset 0x3B1, called far as `0x98:0x3B1`): args (item record index, base type); returns 0 when either is >= 9999, when the base-type row's material (`'ALL ' 4` +4, 15-byte rows at `[0x19CD]`) has 0x80, or when the item record's byte +0x16 (23-byte records at `[0x19C1]`: the enchantment, our DS2 `bonus`) is not 0; else by material & 0x0F through `cs:0x423`: 0 -> -3, 1 -> -1, 2 and 3 -> -2, 4+ -> 0. The same table as DS1's 6868:0411.
- **Material damage, file 0x1D47B** (`0x98:0x42B`): the same guards; table `cs:0x498`: 0 -> -2, 1/2/3 -> -1. The same as DS1's 6868:0489. Called from 9 places (the hit roll, the AI's weapon choice among them).
- **Who hits, ovr4**: 0x5C758 `[bp-8]` = item +0x16 (0 when the attacker has condition 4, `0x608:0x20`), 0x5C772 calls `0x98:0x3B1` and adds it; a melee attack (`[bp+0xE]` <= 1) adds local 0x5DE34 (a penalty <= 0 from `0x98:0x2D9` for a charrec without flag 0x200; not item-related); 0x5C9F8 pushes THAC0 `[bp-0x1E]` (combat record +0x16, adjusted) `- [bp-8]` to the roll 0x5CE80. No base-type +10 read on the to-hit path.
- **Damage, 0x5CE80**: dice +9, sides +8, `[bp-0x14]` = base-type +10 (signed, 0x5CF23) + enchantment +0x16 (skipped when attacker or target has condition 4) + `0x98:0x42B` (0x5CF65).
So DS2 = DS1: to-hit = enchantment + material to-hit; damage = base-type bonus + enchantment + material damage. DS2's material byte is the same code (& 0x0F, bit 0x80 exempt; 64 and 96 count as wooden).

**Change:** `items._material_penalty` no longer skips DS2; `weapon_to_hit` = bonus + material to-hit for both games. 42 DS2 item records change (script over item_records.json): e.g. +1 Chatchka 3 -> 1 (damage 3 stays), Chatchka 2 -> -2 / damage 2 -> 1, Longsword (obsidian, bt 73) 0 -> -2 / damage -1, Quarterstaff/Club/Bow/Arrow/Sling/Darts (wooden) -3 / -2, Mace 1 -> -1, Flameblade 4 -> 0 (metal, base +4: damage only). The default party's wielded weapons (+1 Longsword, +1 Gythka, +4 Dragonsbane) are enchanted, so unchanged.

**Scenario:** `ds2_weapon_to_hit` (Player1 wields DI00633 / DI00733 / DI00612 in turn; GetCombatDetails, THAC0-wise): +1 Longsword Weapon -1 / damage 1, +1 Chatchka Weapon -1 / damage 3, Dagger Weapon 0 + Generic +2 (opcode 54) / damage -1. `harness.py --prove ds2_weapon_to_hit --ds2`: main's game FAIL (Chatchka Weapon -3, i.e. +3), this build PASS.

**Not ported (follow-ups):** condition 4 cancelling the enchantment and the melee penalty 0x5DE34 ([ds2-attack-routine-conditions](/tasks/ds2-attack-routine-conditions.md)); a launcher and its ammo both carry a material to-hit header in GemRB, while DSUN calls the function once per attack ([ranged-material-to-hit-once](/tasks/ranged-material-to-hit-once.md)).

**Result (agent, 2026-12-12):** DS2's DSUN.EXE uses DS1's rule (same material functions and tables, file 0x1D401/0x1D47B; to-hit = enchantment + material, ovr4 0x5C758-0x5C9F8; base-type bonus damage only, 0x5CF23); `items.weapon_to_hit` / `material_damage` now apply it to DS2 (42 DS2 records change), proven by `ds2_weapon_to_hit`.
