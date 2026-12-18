---
type: reference
title: "Monster defenses: 2e books, DS1/DS2 data and the GemRB mechanism"
description: "Per port monster: backstab, weapon limits, magic resistance, immunities, elemental resistances, regeneration from the 2e books (book + PDF page) and from DS1's own creature-type tables, with the GemRB opcode or CRE field that applies each kind."
status: draft
tags: [reference, monsters, rules, ds1, ds2, 2e]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
sources:
  - id: mc
    resource: "Dark Sun Monstrous Compendium (work/2e-text/monstrous-compendium/), MC below"
  - id: mc2
    resource: "Dark Sun MC Appendix II: Terrors Beyond Tyr (work/2e-text/monstrous-compendium-appendix-ii/), MC2 below"
  - id: mm
    resource: "Monstrous Manual pages in the 2e archive (work/2e-text/ad-d-2e-the-complete-advanced-dungeons-dragons-2nd-edition-archive/), MM below"
  - id: bs
    resource: "black-spine (MC reprints: intellect devourer, mind flayer, skeleton, slaad), BS below"
  - id: mm2
    resource: "AD&D 1e Monster Manual II (work/2e-text/ad-d-monster-manual-ii/), MM2 below"
  - id: phb
    resource: "2e Player's Handbook (work/2e-text/tsr-2101-player-s-handbook/), PHB below"
  - id: dsun-exe
    resource: "ref/yuan-ti/.github/instructions/dsun-exe-reference.md, 'Ability bits (3E45:0000)' and 'Elements'; tables in ref/yuan-ti/engine/src/DarkSun.Game/Rules/CreatureRules.cs"
---

# Monster defenses: 2e books, DS1/DS2 data and the GemRB mechanism

Gathered by task [monster-immunities-from-pdfs](/tasks/monster-immunities-from-pdfs.md) (2026-12-10). Nothing here is applied yet; the follow-up tasks at the end do that. Pages are PDF pages (`work/2e-text/<book>/p####.txt` in the main checkout), page lookup from [Monster stat-block pages](monsters.md).

**Which source wins** ([Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md)): DS1's own tables where they exist (the DS1 column), the 2e books where the game is silent. DS2's defense byte is now decoded ("DS2 codes in DS2.EXE"), but the DS2 table below still lists the books: applying DS2's own codes is follow-up work ([monster-defenses-ds2](/tasks/monster-defenses-ds2.md); the attack codes' powers: [ds2-monster-attack-powers](/tasks/ds2-monster-attack-powers.md)).

## What DS1 and DS2 store

- **DS1 creature type** = combat record +0x16 (`monsters.json` `special_atk`; `special_def` is always 0 in a fresh dump, verified 2026-12-10 with `tools/dump_records.py` on `games/Dark Sun`: 0 of 269 records non-zero). The type indexes two DSUN.EXE tables (dsun-exe "Ability bits"): 42 ability masks and 16 resistance rows. A resistance row gives the % of damage taken per element mask (elements: poison, fire, cold, bludgeon, slash, pierce, acid, electricity, negative, magic, psionic, death; a weapon adds +1/+2/+3 bits). This is how DS1 enforces "+N weapon to hit": physical damage at 0 % unless the weapon carries the needed plus.
- **DS1 magic resistance** = character record +0x29 (DSUN.EXE `80F5:1901`; `monsters.json` `magic_resist` since 2026-12-10). Non-zero on: Styr 30, Dark Spider 18, Churr-te-tunk! 18, Babau 50, Dune Reaper 10, Black Mastyrial 10, Rampager 25, Red Slaad 30, Blue Slaad 40, Animated Statue 20, Psurlon/Psurlon Adept 45, Vrock 70 (read 2026-12-10 from SEGOBJEX.GFF; the redumped `monsters.json` gives the same 13).
- **DS1 race 9 (undead)** is engine-coded (`80F5:3280`): immune to mind effects (spell flags 0x26), negative energy and poison.
- **DS1 thri-kreen (race 8)** above level 4 paralyse on their last attack (2d8 rounds).
- **DS2**: combat +0xE / +0xF are a special attack and a special defense byte (`ds2-field-map.md` 18, 19), decoded in DS2.EXE in "DS2 codes in DS2.EXE" below (task [ds2-special-defense-decode](/tasks/ds2-special-defense-decode.md)). **DS2 magic resistance** = charrec +0x23 (ovr28+0x16B5). Non-zero defense codes: Aurumvorax 1, Giant Skeleton 2, Magma Golem 3, Shambling Mound 4, Bit o'Tarrasque/Tarrasque 5 (Tarrasque also attack 13), Traxiss/Giant Snake 5, Kartang 6, Skeleton Warrior 7, lesser elementals 9, greater elementals 10, Obsidian Golem/Int. Devourer 11, Int.Devourer/Scout 12, Lord Warrior 13, Air Drake 14, Fire Drake 15, Rybochka 16. The groupings match the books (elementals by size, golems, drakes), so it is a per-kind defense table like DS1's (confirmed: it indexes two DS2.EXE masks, below).
- **Backstab**: neither game marks a creature as immune (DS1's rear rule in [ds-vs-gemrb](/decisions/ds-vs-gemrb.md) "Flank and backstab" names no exemption). The 2e rule, PHB p87-88: the victim must be "generally humanoid" (an ogre yes, a beholder no), have "a definable back (which leaves out most slimes, jellies, oozes)", and the thief must reach a vital area (giants only from a ledge). The port applies the tables' Backstab column: `tools/actors.py` `backstab_immune` (DS1 by creature type plus the type-0/31 kinds by name, DS2 by name; giants count as immune, the port has no ledges) gives each "no" CRE opcode 0x124 (scenario `backstab_immune_monster`).

## DS2 codes in DS2.EXE

Read 2026-12-10 (task [ds2-special-defense-decode](/tasks/ds2-special-defense-decode.md)) in `games/Dark Sun 2/DSUN.EXE` with `tools/x86dis16.py`. Overlays are located with `ovr-map.py --json`. Overlay file starts: ovr4 `0x5A920`, ovr28 `0x83400`, ovr29 `0x87310`. DGROUP is file `0x4D000`. Combat records are 0x31 bytes at far pointer `DS:0x19C9`; charrecs are 0x42 bytes at `DS:0x19C5`, indexed by combat +4.

**Defense byte +0xF: resistance routine ovr28+0x1C52** (args: creature, a far record, element mask `[bp+0xC]`; result = % of damage taken, start 100):
1. Code c ≥ 0x12: no table, so 100 %.
2. Immunity word I = `DS:0x2588 + 2c` (file `0x4F588`, 18 words). Case A: I & elements & 0x38 (bludgeon/slash/pierce) is non-zero. Then the creature takes 0 % only when I's plus bits (& 0xB000) are above the weapon's (elements & 0xB000). Case B: otherwise, any overlap of I with the elements gives 0 %.
3. If c < 7, the halving word H = `DS:0x25AC + 2c` (file `0x4F5AC`): any overlap with the elements halves the result.
4. Then the target's protection conditions halve it again (bits 0x4 / 0x2 / 0x80 / 0x6 from the far record's flags, as DS1 does).

The element bits are DS1's (poison 0x1, fire 0x2, cold 0x4, bludgeon 0x8, slash 0x10, pierce 0x20, acid 0x40, electricity 0x80, negative 0x100, magic 0x200, psionic 0x400, death 0x800; weapon +1/+2/+3 = 0x1000/0x3000/0xB000). Evidence: the routine masks 0x38 and 0xB000, the Fire Drake's word is 0x2, and Fire Shield returns fire as 0x202. A physical bit in I with no plus bits never protects, because 0 is never above the weapon's plus. So the physical bits of codes 2, 3, 4, 5, 7, 8, 11 and 13 have no effect. Their non-physical bits still give immunity to spells that carry no physical bit.

| code | I | H (c < 7) | effect in DS2.EXE | DS2 creatures |
|---|---|---|---|---|
| 0 | 0 | 0 | none | most |
| 1 | 0x0001 | 0x000A | immune poison; half fire, bludgeon | Aurumvorax |
| 2 | 0x07FF | 0x0014 | immune poison, fire, cold, acid, electricity, negative, magic, psionic; half cold, slash | Giant Skeleton |
| 3 | 0x0D3F | 0x0080 | immune poison, fire, cold, negative, psionic, death; half electricity | Magma Golem |
| 4 | 0x000A | 0x0030 | immune fire; half slash, pierce | Shambling Mound |
| 5 | 0x003A | 0 | immune fire | Tarrasque, Bit o'Tarrasque, Traxiss, Giant Snake |
| 6 | 0 | 0x0086 | half fire, cold, electricity | Kartang |
| 7 | 0x093D | (not read) | immune poison, cold, negative, death | Skeleton Warrior |
| 8 | 0x0038 | (not read) | nothing (physical bits only, no plus) | none |
| 9 | 0x1038 | (not read) | physical damage only from +1 or better | lesser elementals |
| 10 | 0x3038 | (not read) | physical damage only from +2 or better | greater elementals |
| 11 | 0x0D39 | (not read) | immune poison, negative, psionic, death | Obsidian Golem, Int. Devourer |
| 12 | 0x303A | (not read) | immune fire; physical only from +2 or better | Int.Devourer, Scout |
| 13 | 0x09BD | (not read) | immune poison, cold, electricity, negative, death | Lord Warrior |
| 14 | 0x4000 | (not read) | bit 0x4000 only (no DS1 meaning); see the spell filter | Air Drake |
| 15 | 0x0002 | (not read) | immune fire | Fire Drake |
| 16 | 0xFFFF | (not read) | immune to every non-physical element; physical only from +3 | Rybochka |
| 17 | 0x0400 | (not read) | immune psionic | none |

**Spell filter in ovr28** (purpose not traced further; it rejects a spell by jumping to ovr28+0x1162):
- I = 0xFFFF (code 16) rejects at +0xED4 and +0x1151.
- I & 0x4000 (code 14) rejects at +0x1621.
- Codes 2 and 12 get a special check at +0x192 and +0x1CF (far `0xC8:0x35EF`).

**Attack byte +0xE: ovr29+0x149 `(code, mode)` returns a monster power id, or −1.** Ids 270–319 are the catalogue's innate `MONS<id>` rows (`ref/opends/docs/catalogues/spell-catalogue-ds2.md`). Example: Fire Drake 3 maps to MONS291, 4d10 fire breath.
- **Mode 0** (the creature's own power; read by ovr4+0x15D6, ovr5+0x80E/0x83C and ovr28+0x1526): 1 → 289 (2d6 bludgeon breath), 2 → 290 (1d2, Suffocating, save vs petrification), 3 → 291 (4d10 fire breath), 4 → 292, 6 → 293 (4d6 bludgeon, area 720), 7 → 288 (Engulfed), 9 → 295 (2d6, Blind), 10 → 298 (10d6 fire), 12 → 300 (psionic blast, Paralyzed 3d4 rounds), 15 → 304 (Paralyzed 2d4 rounds, save vs poison), 17 → 27 (Dispel Magic), 19 → 319 (Confused), 20 → 288 (Engulfed).
- **On-hit modes** (ovr29+0x0, the attacker's code; the mode comes from the attack index: 0 gives mode 1, equal to the last index gives mode 2, otherwise mode 3).
  - Mode 1: 1–4 and 18 → 286 (eff 65, No Attacks), 8 → 294 (Afraid), 16 → 318 (Bitten).
  - Mode 2: 1–4 and 18 → 287 (eff 66, Cannot Move) while global `DS:0x420E` ≤ 0x13, else 288. 13 → 288 when `DS:0x420E` ≥ 0x12. 14 → 303 (2d9, Petrified).
  - Modes 1–3 then override: 10 and 20 → 297 (Burning 1d10), 11 → 270 (Paralyzed), 12 → 301.
  - A 288 (Engulfed) is dropped when the target is already engulfed (condition 30).
- **Mode 4** (ovr29+0x110) is checked after the hit. Code 10 → 284, cast back at the other creature. It tests the second creature's code but reads the first's, so it looks like a DS2 bug.
- ovr28+0x1502–0x159C also rejects a spell that is one of the creature's own mode 0, 1 or 4 powers.
- Codes 5, 8, 11, 13, 14, 16 and 18 have no mode-0 power. Code 15 is the race-12 NPC group (Elovan, Kell, Verini, ...).

**Port of the attack byte** (task [ds2-monster-attack-powers](/tasks/ds2-monster-attack-powers.md), 2026-12-11): `spells.MONS` writes each power as `DSMN<id>.SPL` (innate, built into DS2's `projectl.ids`; `spells.write_mons`). Mode 0 (`spells.MONS_OWN`): the CRE memorises one copy (`actors.mons_powers`) and DS2's DSCOMBAT casts it before its spells (`dscombat.mons_blocks`; touch powers in reach, area powers with the area-spell aim check, Earth Tremor 293 centred on the caster). When DS2 itself uses a mode-0 power is not traced, so the port uses it once a fight. Modes 1-3 (`spells.MONS_ON_HIT`): the creature's natural weapon (`DN<dice><sides><bonus><code>`) carries the power's effects, each with the share of attacks of its attack indices as a probability (Air Drake: No Attacks on 29 % of hits, Cannot Move on 14 %; `actors.on_hit_effects`). Every creature with an on-hit code is unarmed. Kept or dropped:
- Code 4's 292 and code 12's 301 have no damage and no condition: dropped. No creature has codes 4, 16 or 18.
- Code 14's 303 is mode 2 only; its creatures (snakes, yuan-ti, Kartang, Traxiss) have one attack, which is mode 1, so DS2 never applies it either.
- `DS:0x420E` is not traced: codes 1-3 take 287 (Cannot Move), and the Tarrasque (13) gets no 288.
- Mode 4 (Magma Golem, 284): dropped. 284 has no damage or condition, and the routine reads the wrong creature's code.
- Not traced, so simplified: Engulfed (288) holds for the fight, Suffocating (condition 100, Earth Drake 290) is only its 1d2, and Burning (297) is its 1d10 once.
- Scenario `ds2_fire_drake_breath`.

**Magic resistance: ovr28+0x16B5** `(slot, spell)`. MR = charrec +0x23 (signed byte). Then:
1. +75 when byte 8 bit 0x1 of the slot's condition summary (`0x608:0x25`, a buffer at `[bp-0x12]`) is set and the spell record's +0x11 has a 0x26 bit (DS1's mind-effect flags).
2. MR is halved when byte 7 bit 0x20 of that summary is set.
3. Spell 0x40 subtracts 30 + `[bp+0xA]`.
4. The result is at least 0, and is returned as the % for the d100.

There is no DS1-style +0x29 byte: DS2's charrec drops 6 bytes before the stats, so +0x29 − 6 = +0x23. Values follow the clue book (Mindflayer 90; `object-formats.md` 2.4).

## DS1 creatures

Type = DS1 creature type. "DS1" = what the DS1 tables give. Backstab = PHB p87-88 judgement (no: not humanoid or no back).

**DS1 tables applied** ([monster-defenses-ds1-tables](/tasks/monster-defenses-ds1-tables.md), 2026-12-10): `tools/actors.py` `ds1_defenses` gives every DS1 CRE (not DS2) its "DS1 tables" column: `DS1_TYPE_DEFENSES` (the resistance rows: 0x78 P1 0 for "+1 weapon", P1 1 for "+2"; resist bytes 0x59-0x63, 100 = immune, magic fire/cold follow fire/cold, piercing also sets missile), `DS1_TYPE_BITS` (bit 5: 0x65 on charm 5 and hold 109/175; bit 9: 0x65 on 176, the port's Stuck; bit 17: 0x62 1 hp every 2 s = 3 a round), race 9 (the bit-5 list plus sleep 39, fear 24, poison 25, level drain 216) and record +0x29 as CRE 0x5D (`monsters.json` `magic_resist`). Poison 0 % = 0x65 on 25. Fire elementals: DS1's rows are swapped (a clear bug, fixed per [ds-vs-gemrb](/decisions/ds-vs-gemrb.md)): type 32 needs +2 and type 33 +1, both immune to fire (yuan-ti `FireElementalResistances`). Psionic entries (types 2, 10, 12 at 50 % made full, 15, 23) are applied as 0xCD Protection:SecondaryType 14 ([monster-psionic-immunity](/tasks/monster-psionic-immunity.md), see "GemRB mechanism per defense kind"). Not applied (no GemRB mechanism): negative-energy entries (types 2, 10, 12, 15, 23), the rampager's "magic weapons do full" (it takes half from every weapon), the "off the ground" bits. Scenario `ds1_shadow_weapon_immunity`.

| Creature (type) | DS1 tables | 2e books (page) | Backstab |
|---|---|---|---|
| Air, Earth, Water Elemental (7) | physical and +1 at 0 %: needs +2; flies (air) | Greater: +3 weapon to hit, MR 50 %/25 % (MC p36-39); MM elementals p1331/p1334 +2 | no (no anatomy) |
| Fire Elemental (32) | physical and fire 0 %, +1 hits (rows swapped with type 33, a DS1 bug: yuan-ti's `Fixes.FireElementalResistances`); flies | +3 weapon (MC p38) | no |
| Lesser Air/Earth/Water (8) | physical 0 %, +1 hits | +1 or better to hit, MR nil (MC p40-41) | no |
| Lsr Fire Elem (33) | physical and +1 at 0 %: needs +2 (swapped, see above) | +1 or better to hit (MC p41) | no |
| Dust Devil, Insect Swarm (type 0, race 14) | none | dust devil = lesser air elemental (MC p40); insect swarm: nil (MC p55) | no |
| Babau (3) | physical 0 %, magic/+1 hits; MR 50; gaze = enfeeblement; first attack corrodes armour/weapon | 1e: +1 weapon, iron/silver table (MM2 p37) | yes (humanoid) |
| Vrock (25) | physical and +1 at 0 %: needs +2; MR 70; flies; can't be surprised (guess) | tanar'ri table: fire (non-magical) none, poison none, electricity none, cold/gas/magic fire half, iron and silver full (MM p1904-1905) | yes |
| Dark Spider (1/5), Spider Mage, the -tunk! spiders (5) | poison 0 %; immune to charm/hold (bit 5); regenerates 3/round (bit 17, dark spiders); poison bite (bit 13); MR 18 | dark spider: nil defenses (MC2 p101) | no (not humanoid) |
| Mastyrial, Black Mastyrial, Alita (11) | bludgeoning 0 %; regenerates 3/round; 30-point poison sting | immune to blunt weapons, regenerates 3 hp/round, poison (MC2 p69) | no |
| Rampager (12) | physical and psionic at 50 %; burrows; acid bite; MR 25 | half damage from non-metal weapons, immune to psionics, MR 25 %, fear (MC p85) | no |
| Shadow, Shadow Guard/King/Prince/Worker, Cragg, Tanelyv, Tristram, Tynan (13, race 9) | physical 0 %, magic/+1 hits; immune to charm/hold, can't be Stuck; paralysing touch; undead immunities | MM Shadow (p1841): +1 weapon to hit, immune to sleep/charm/hold and cold, strength drain. DS1's Shadow King/Prince/Worker are most likely its Shadow People rather than the MM undead (not checked against the manual): use DS1's numbers | no (shadow) |
| Shadow (15) | physical, poison and negative 0 %; any +N weapon hits | as above | no |
| Red Slaad (16) | regenerates 3/round; immune to Wall of Fog; MR 30 | regenerates 3 hp/round, MR 30 % (BS p293) | yes |
| Blue Slaad (17) | physical 0 %, magic/+1 hits; disease bite; MR 40 | +1 or better weapons to hit, MR 40 % (BS p293) | yes |
| Ssurran, Tribesman, Laussa, Ssovan, Rogue Shaman, Shaman Follower (19) | fire 50 % | half damage from fire (MC2 p104) | yes |
| Animated Statue (21) | fire and cold 0 %; MR 20 | MM stone golem variants (p1506) loosely | no (construct, no vitals) |
| Dagolar Slime, Tyrian Slime (22) | fire, bludgeon, pierce, acid 0 %; only slashing hurts; acid touch | MM oozes/slimes (p1759): defenses vary by kind | no (PHB: slimes) |
| Psurlon, Psurlon Adept (23) | physical, poison, negative 0 %; any +N weapon; immune to charm/hold; MR 45 | +1 weapon or 6 HD attacker to hit, MR 40-60 % (MC2 p83) | no (worm) |
| Xorn (27) | fire and cold 0 %, electricity 50 %; burrows; can't be Stuck | immune to fire and cold, electricity half (none on a save), edged weapons half (MM p1973) | no |
| Wyvern (26) | flies; poison sting (death after 10 charges) | poison sting, nil defenses (MM p1971) | no |
| Otyugh (0, race 12; D1C00178, spawned by D1RG2A.baf and DS1203.baf) | none (type 0, MR 0); bite 1d8 + 1d4+1 | grab, disease (bite 90 % to infect: 80 % debilitating, 20 % fatal; immune to its own diseases), never surprised, MR nil (archive MM p1773-1775) | no (three-legged blob, no definable back) |
| Bulette (4) | burrows | nil (MM p1151) | no |
| Dune Reaper (6) | burrows; MR 10 | MR 10 % drone / 25 % warrior (MC2 p33) | no |
| Fire Eel (9) | burrows | no 2e entry | no |
| Sand Howler (14) | (AI ability only) | paralysing gaze, nil defenses (MC2 p91) | no |
| Silt Horror, Silt Runner | none | silt horror: air jet escape (MC p80); runner nil (MC p82) | horror no; runner yes |
| Thri-kreen, Tohr-kreen, K'ratchek, Mehtar, Guardian (race 8) | paralysing last attack above level 4 | thri-kreen immune to charm person and hold person, dodge missiles (MC2 p111); tohr-kreen dodge missiles on 11+ (MC p92) | yes (humanoid enough) |
| Zombie and other race 9 (Skull Elder) | undead immunities | MM Zombie (p1990): immune to sleep, charm, hold, death magic, poison, cold | yes |
| Djinn (race 14) | none | MM Genie (p1398): djinni MR nil; flies, invisibility | yes |
| Slig, Styr (0, MR 30), Strine (20), First Folk/Outcast/Undermt Folk (24), Magera, Screamer Beetle, Drummer, Blind One (31), Daggoran (30), Evard's Tentacle, Mountain Stalker | First Folk immune to charm/hold (bit 5); Styr can't be surprised (guess) | Slig nil (MC2 p99); Evard's tentacles is a spell (MC2 p105); the rest have no 2e stat block | beetle, tentacle no; humanoids yes |

## DS2 creatures

DS2 code = the special-defense byte (decoded in "DS2 codes in DS2.EXE" above). All defenses below are from the books.

**DS2 codes applied** ([monster-defenses-ds2](/tasks/monster-defenses-ds2.md), 2026-12-10): `tools/actors.py` `ds2_defenses` gives every DS2 CRE what DS2.EXE does, not the books: `DS2_CODE_DEFENSES` per code from the I/H table above (codes 9/10/12/16 = 0x78 P1 0/1/1/2; resist bytes 100 for an I element, 50 for an H element, fire/cold also set magic fire/cold, piercing also missile; poison = 0x65 on 25), DS2's magic resistance charrec +0x23 as CRE 0x5D (`monsters.json` `magic_resist`, parsed since this task: Mindflayer/Mind Flayer/Prim. Marakian/Lord Warrior/SkeletonWarrior 90, Garzak/Psurlon 45, Great/Greater Feyr 40, Gr./Grt Air/Earth/Fire Elem 25, Aravinda 25, Yuan-ti/Jann/Guards/... 20; Grtr Water Elem 0), and race 9 the DS1 undead 0x65 list (charm, hold, sleep, fear, poison, level drain). Book-only defenses DS2.EXE does not have are not applied (tarrasque +1 weapon and regeneration, skeleton warrior's magic-weapons-only, shambling mound's blunt immunity: its I bit 0x8 has no plus, so DS2 never uses it). Negative, death and "magic"-element bits have no mechanism; the psionic bit 0x400 (codes 2, 3, 11, 17) is 0xCD Protection:SecondaryType 14 (monster-psionic-immunity). Scenario `ds2_greater_elemental_weapon_immunity`.

| Creature (DS2 code) | 2e books (page) | Backstab |
|---|---|---|
| Air/Earth/Fire/Water Elemental (9) | lesser: +1 weapon to hit (MC p40-41) | no |
| Grt Air/Earth/Fire/Water Elem (10) | +3 weapon to hit, MR 50 %/25 % (MC p36-39) | no |
| Air Drake (14), Earth Drake (0), Fire Drake (15) | special defense "Psionic" (psionic powers: mind blank, tower of iron will), MR nil (MC p28-30) | no |
| Obsidian Golem (11) | immune to spells of casters below 7 HD/levels, and to all preserver spells (MC p50) | no |
| Magma Golem (3) | immune to fire and cold, half damage from electricity (MC2 p50) | no |
| Tarrasque, Bit o'Tarrasque (5) | +1 weapon to hit, immune to heat/fire and all psionics, regenerates 1 hp/round, reflects 1 in 6 rays/cones back at the caster (MM p1907) | no |
| Shambling Mound (4) | immune to blunt weapons, half from piercing/slashing, immune to fire, half or none from cold, electricity makes it stronger (MM p1799) | no |
| Aurumvorax (1) | half damage from blunt weapons, immune to small fires, half from magical fire (MM p1098) | no |
| Giant Skeleton (2) | immune to fire and to sleep/charm/hold and mind spells, half from cold, half from edged/piercing, 1 per die from missiles (MM p1852) | no |
| Skeleton Warrior (7), Lord Warrior (13) | only magical weapons hit, MR 90 % (MM p1854) | no (skeleton) |
| Other undead: Revenant, Shadow, Soulshard, Zombie (race 9) | revenant: regenerates 3/round (not fire), immune to acid and gas (MM p1818); shadow see DS1; zombie see DS1 | zombie yes, rest no |
| Int. Devourer, Int.Devourer (11/12) | +3 weapon to hit, immune to fire, 1 hp per die from electricity (BS p284) | no |
| Mind Flayer, Mindflayer, Prim. Marakian | MR 90 % (BS p289); Marakian: no 2e entry | yes |
| Umber Hulk | nil (MM p1938) | no |
| Yuan-ti, Traxiss, Kartang (race 15) | MR 20 % (MM p1978) | yes |
| Giant Snake | nil (MM p1862) | no |
| Jann | MR 20 % (MM p1398, fifth column) | yes |
| Great Feyr, Greater Feyr | MR 40 %, unaffected by sunlight; invisibility (MM p1372) | no |
| Beasthead Giant | desert giants resistant to all psionics: "may save versus spells to totally negate the effect"; beasthead stat block nil, but its text gives it "the same resistance to psionic powers that desert giants do" (MC p46). The port gives it nothing yet: GemRB has no per-attack save protection ([beasthead-giant-psionic-save](/tasks/beasthead-giant-psionic-save.md)) | only from a height (PHB p88) |
| Dust devil | lesser air elemental (MC p40) | no |
| Sundew | MM p1796 (plant) | no |
| Psurlon | see DS1 (MC2 p83) | no |
| No 2e entry: Snappersaw, Brainsniffer, Mordenk's Sword (a spell), Rybochka (16), Scout (12) | — | — |

The named NPCs of race 12 (Aravinda, Elovan, Kell, Verini, ...) are DS2's verini (intelligent amphibians, strings @386; Aravinda is a pyreen), not monsters with a stat block; they take nothing here. So are the other named race-12/15/0 records with no 2e stat block (Ptar and Ptar's Friend, Garzak, Asim Drac, Treasure Guard, Jestris, the special-attack-15 group Brotel/Fori/Galinix/Xarax/Zydeko/...), and Thy-rohk (race 8) takes the thri-kreen row.

**Coverage check (2026-12-10, after verifier fail 1):** every DS1 record with no class (the monsters: 30 names in `extract/ds1/records/monsters.json`) is in the DS1 table; Otyugh had been missed and is now in it. The classed DS1 records are people, except the -tunk! spiders (race 10, type 5: dark spider row) and Skull Elder (race 9: undead row). DS2: every record of race 0, 8, 9, 12, 14, 15, 16 was read by name; the monsters are in the DS2 table, the rest are the named NPCs above.

## GemRB mechanism per defense kind

All go in the CRE: header bytes, or effects in its effect list (`make_cre(effects=...)`, `tools/ie/formats.py`).

| Defense | GemRB mechanism |
|---|---|
| Backstab immunity | opcode 0x124 Protection:Backstab, Parameter2 = 1, sets stat IE_DISABLEBACKSTAB 175 (`FXOpcodes.cpp` `fx_no_backstab_modifier`). [combat-flank-backstab](/tasks/combat-flank-backstab.md)'s rear-attack stand-in already reads stat 175; [thief-stealth-mode](/tasks/thief-stealth-mode.md)'s backstab is skipped by GemRB itself (`Actor.cpp` checks it). |
| +N weapon to hit | opcode 0x78 Protection:Weapons, Parameter2 = 0, Parameter1 = highest enchantment it ignores ("+1 or better" = 0, "+2" = 1, "+3" = 2; `EffectQueue::WeaponImmunity`: P1 0 blocks unenchanted, P1 n blocks enchantment ≤ n). The port's ITMs carry the enchantment (`items.write_itm` `enchant`). |
| Silver / cold iron | opcode 0x78 Parameter2 3/4 (silver), 10/11 (cold iron); the port has no silver or iron items flagged, so none needed now |
| Blunt / edged / piercing / missile limits | CRE resist bytes 0x60 slashing, 0x61 crushing, 0x62 piercing, 0x63 missile (0-100; 100 = immune) |
| Magic resistance | CRE 0x5D resist magic (or opcode 0xA6) |
| Fire, cold, electricity, acid | CRE 0x59 fire, 0x5A cold, 0x5B electricity, 0x5C acid, 0x5E magic fire, 0x5F magic cold |
| Poison | opcode 0xAD PoisonResistanceModifier, or 0x65 Protection:Opcode on 0x19 (poison) |
| Sleep, charm, hold, fear, death magic, level drain, disease | opcode 0x65 Protection:Opcode per opcode (names from `gemrb/override/effects.ids`: sleep 0x27 State:Helpless, charm 0x05, hold 0x6D/0xAF, fear 0x18 State:Panic, death 0x0D/0x37/0xD1, level drain 0xD8, disease 0x4E) |
| Psionics | none built in: the port fakes psionics with SPLs ([Psionics](/gameplay/psionics.md)). Every psionic power SPL (`spells.spl`, game `psi`) has secondary type 14 (`spells.PSI_SECTYPE`, header 0x27; BG2 uses 1-13, GemRB reads 4 as "pierce"), and `actors.ds1_defenses` / `ds2_defenses` give DS1 types 2, 10, 12, 15, 23 and DS2 codes 2, 3, 11, 17 opcode 0xCD Protection:SecondaryType P2 14 (monster-psionic-immunity, 2026-12-11), plus by name (`actors.PSI_IMMUNE_DS2_NAMES`) the Tarrasque and Bit o'Tarrasque, immune in the 2e book only (the user's call, monster-psionic-immunity-books; scenario `ds2_tarrasque_psionic_immunity`). GemRB checks it for every effect of a spell cast by someone else (`EffectQueue.cpp` "Resisted by usage/secondary type"), so a monster's own powers on itself still work. All or nothing: the rampager's DS1 50 % became full immunity (the 2e book's). Scenario `ds2_magma_golem_psionic_immunity` |
| Regeneration | opcode 0x62 State:Regenerating (permanent, 3 hp per round) |
| Spell immunity by caster level / caster class (obsidian golem) | none exact; 0x66 Protection:SpellLevel approximates "below 7 HD" by spell level |
| Reflection of spells (tarrasque) | none for a 1-in-6 chance; 0xC5 Bounce:Projectile and 0xC7 Bounce:SpellLevel are all-or-nothing |
| Dodge missiles (kreen) | none exact; CRE 0x63 missile resist approximates |
| Never surprised, burrowing, flying | none (GemRB has no surprise round); DS1's "off the ground" bits only matter for lingering area spells |
| Undead immunities (race 9) | none automatic: the 0x65 list above on each undead CRE |

## Defenses with no GemRB mechanism
Caster-level spell immunity, partial spell reflection, missile dodging, never surprised, burrowing/flying immunity to ground spells, "hit only by creatures of 6 HD or more" (psurlon), electricity strengthening the shambling mound.
