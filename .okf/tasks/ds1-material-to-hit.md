---
type: task
title: 'DS1 weapon material: does the non-metal penalty also lower to-hit?'
description: 'DSUN.EXE 6868:0489 lowers a non-metal weapon''s damage (wood -2, bone/stone/obsidian -1); the port applies it to damage only. Check whether DS1 also takes it off the attack roll and match the ITMs.'
status: draft
task_state: done
parent: ds1-long-sword-material-damage
priority: 7
size: S
depends_on: []
touches: [tools/items.py, tests/scenarios/ds1_default_party.json, tests/scenarios/creature_equipment.json, .okf/conversion/item-conversion.md]
verify: [ds1_default_party, creature_equipment]
tags: [ds1, items, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS1 weapon material: to-hit

**Opened (agent, 2026-12-10):** follow-up of [ds1-long-sword-material-damage](/tasks/ds1-long-sword-material-damage.md), which wrote `items.material_damage` into the ITM damage bonus only (the to-hit bonus stays the plain enchantment). Justification: if DSUN's attack routine also reads the material penalty, the port's bone/obsidian/wooden weapons hit 1-2 points too often.

## Do
- Trace the callers of 6868:0489 in DSUN.EXE (or a capture that shows THAC0 with a metal vs bone weapon) and see whether the penalty reaches the to-hit roll.
- If it does, pass it into `ext_header`'s to-hit too and extend `ds1_default_party`.

## Done when
The port's DS1 weapon to-hit matches DSUN's rule, with the evidence noted here.

## Findings (agent, 2026-12-11)
Disassembled the DS1 GOG `DSUN.EXE` with its overlays unpacked (`ref/yuan-ti/src/ovl_unpack.py` -> `DSUN_FLAT.EXE`, MZ header 0xDB50, so `seg:off` = file 0xDB50 + seg*16 + off; `ndisasm -b16`). Symbols: `ref/yuan-ti/tools/ghidra/symbols.tsv` lines 556-557.
- **To-hit has its own table, 6868:0411** (`weapon_material_to_hit`): `xor dx,dx`; return 0 if IT1R +8 material & 0x80, or the item record's +0x14 bonus != 0; else by material & 0x0F through the jump table at cs:0481: 0 -> `sub dx,3`, 1 -> `dec dx`, 2 and 3 -> `sub dx,2`, 4+ -> 0. So wooden -3, bone -1, stone -2, obsidian -2.
- **It reaches the roll**: `612E:1359` (who hits) at 0x14AE loads `[item+0x14]` into `[bp-8]`, calls `41F1:004D` (stub: `jmp 6868:0411`) with (item, base type) and adds the result to `[bp-8]`; at 0x16E6 the target number is THAC0 `[bp-0x20]` (combat record +0x1F, less AC) `- [bp-8]`. So the penalty lowers to-hit.
- **Damage (6868:0489, stub 41F1:0052) has the same guards**: no penalty when the item bonus != 0, and it uses material & 0x0F, not the exact byte. The port applied it to 14 magic non-metal DS1 weapons (Bloodwrath, +3 Gythka, Swiftbite, Dark Flame, Draketooth, Cahulaks, Balk's Staff, Blackmace, ...) and missed material 64 (Broken Weapon x2, Quicksilver Glove: wooden). The AI's weapon score (612E:0350 calls 41F1:0052 at 0x478) uses the same function, so `melee_score` follows.
- **IT1R +0x0E (`bt.mod`) is damage only**: to-hit starts from `[item+0x14]`; the port had put `bt.mod` into the header's THAC0 bonus too (chatkcha +2, 8 more base types).

**Change:** `items.material_to_hit` / `material_damage(bt, rec)` (shared guard `_material_penalty`), `weapon_to_hit` (DS1: bonus + material to-hit; DS2 unchanged: mod + bonus). Default party wielded to-hit: club 0, chatkcha 0 (was +2), quarterstaff 0, bone long sword -1 (was 0).
- **GemRB 0.9.5 can't hold a negative header to-hit**: `ITMImporter` reads `THAC0Bonus` with `ReadWord` into an `ieWord`; the first run with -1 in the header gave `ToHitStats['Weapon']` = -65535 for the bone sword (a weapon that never hits). So `convert` writes the header as `max(0, to-hit)` and a negative one as an equipped opcode 54 (melee weapons' equipped effects apply only while selected, `Inventory::SetEquippedSlot` -> `AddSlotEffects`). 14 DS1 weapon records get it (Broken Weapon, Dagger, Gythka, Long Sword, Mace, Polearm, Quicksilver Glove, Wyvern Hook, pick, a Cahulaks); before this change no DS1 weapon had a negative to-hit, so nothing shipped was hit by the unsigned read.
- **Checked in game**: `ds1_default_party` PASS, new check `ToHitStats` (Weapon, Generic) = (0,0) (0,0) (0,0) (0,+1): the bone sword's -1 shows THAC0-wise as Generic +1 (as the difficulty to-hit bonus shows as a lower Generic). `creature_equipment` PASS after its THAC0 expect moved 15 -> 17: Arant wields DI01013, the obsidian long sword (-2), so DS's effective THAC0 13 + 2, plus the port's +2 stars offset.

**Result (agent, 2026-12-11):** DS1 weapon to-hit now follows DSUN 612E:1359: item bonus + 6868:0411 material penalty (wooden -3, bone -1, stone/obsidian -2; none with a bonus or material bit 0x80), no IT1R damage bonus; damage and the AI score skip the penalty for bonus weapons too; negative to-hit is an equipped opcode 54 since 0.9.5 reads the header unsigned.
