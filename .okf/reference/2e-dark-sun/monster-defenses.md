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

**Which source wins** ([Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md)): DS1's own tables where they exist (the DS1 column), the 2e books where the game is silent. DS2's defense byte is not decoded yet, so DS2 creatures take the books for now.

## What DS1 and DS2 store

- **DS1 creature type** = combat record +0x16 (`monsters.json` `special_atk`; `special_def` is always 0 in a fresh dump, verified 2026-12-10 with `tools/dump_records.py` on `games/Dark Sun`: 0 of 269 records non-zero). The type indexes two DSUN.EXE tables (dsun-exe "Ability bits"): 42 ability masks and 16 resistance rows. A resistance row gives the % of damage taken per element mask (elements: poison, fire, cold, bludgeon, slash, pierce, acid, electricity, negative, magic, psionic, death; a weapon adds +1/+2/+3 bits). This is how DS1 enforces "+N weapon to hit": physical damage at 0 % unless the weapon carries the needed plus.
- **DS1 magic resistance** = character record +0x29 (DSUN.EXE `80F5:1901`). Non-zero on: Styr 30, Dark Spider 18, Churr-te-tunk! 18, Babau 50, Dune Reaper 10, Black Mastyrial 10, Rampager 25, Red Slaad 30, Blue Slaad 40, Animated Statue 20, Psurlon/Psurlon Adept 45, Vrock 70 (read 2026-12-10 from SEGOBJEX.GFF; `monsters.json` does not carry it).
- **DS1 race 9 (undead)** is engine-coded (`80F5:3280`): immune to mind effects (spell flags 0x26), negative energy and poison.
- **DS1 thri-kreen (race 8)** above level 4 paralyse on their last attack (2d8 rounds).
- **DS2**: combat +0xE / +0xF are a special attack and a special defense byte (`ds2-field-map.md` 18, 19). Meaning not decoded. Non-zero defense codes: Aurumvorax 1, Giant Skeleton 2, Magma Golem 3, Shambling Mound 4, Bit o'Tarrasque/Tarrasque 5 (Tarrasque also attack 13), Traxiss/Giant Snake 5, Kartang 6, Skeleton Warrior 7, lesser elementals 9, greater elementals 10, Obsidian Golem/Int. Devourer 11, Int.Devourer/Scout 12, Lord Warrior 13, Air Drake 14, Fire Drake 15, Rybochka 16. The groupings match the books (elementals by size, golems, drakes), so it is a per-kind defense table like DS1's.
- **Backstab**: neither game marks a creature as immune (DS1's rear rule in [ds-vs-gemrb](/decisions/ds-vs-gemrb.md) "Flank and backstab" names no exemption). The 2e rule, PHB p87-88: the victim must be "generally humanoid" (an ogre yes, a beholder no), have "a definable back (which leaves out most slimes, jellies, oozes)", and the thief must reach a vital area (giants only from a ledge).

## DS1 creatures

Type = DS1 creature type. "DS1" = what the DS1 tables give. Backstab = PHB p87-88 judgement (no: not humanoid or no back).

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

DS2 code = the undecoded special-defense byte (above). All defenses below are from the books.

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
| Beasthead Giant | desert giants resistant to all psionics; beasthead nil (MC p46) | only from a height (PHB p88) |
| Dust devil | lesser air elemental (MC p40) | no |
| Sundew | MM p1796 (plant) | no |
| Psurlon | see DS1 (MC2 p83) | no |
| No 2e entry: Snappersaw, Brainsniffer, Mordenk's Sword (a spell), Rybochka (16), Scout (12) | — | — |

The named NPCs of race 12 (Aravinda, Elovan, Kell, Verini, ...) are people of DS2's monster races, not monsters; they take nothing here. So are the other named race-12/15/0 records with no 2e stat block (Ptar and Ptar's Friend, Garzak, Asim Drac, Treasure Guard, Jestris, the special-attack-15 group Brotel/Fori/Galinix/Xarax/Zydeko/...), and Thy-rohk (race 8) takes the thri-kreen row.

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
| Psionics | none built in: the port fakes psionics with SPLs ([Psionics](/gameplay/psionics.md)); 0xCE Protection:Spell per psionic SPL, or 0xCD Protection:SecondaryType once those SPLs share a secondary type |
| Regeneration | opcode 0x62 State:Regenerating (permanent, 3 hp per round) |
| Spell immunity by caster level / caster class (obsidian golem) | none exact; 0x66 Protection:SpellLevel approximates "below 7 HD" by spell level |
| Reflection of spells (tarrasque) | none for a 1-in-6 chance; 0xC5 Bounce:Projectile and 0xC7 Bounce:SpellLevel are all-or-nothing |
| Dodge missiles (kreen) | none exact; CRE 0x63 missile resist approximates |
| Never surprised, burrowing, flying | none (GemRB has no surprise round); DS1's "off the ground" bits only matter for lingering area spells |
| Undead immunities (race 9) | none automatic: the 0x65 list above on each undead CRE |

## Defenses with no GemRB mechanism
Caster-level spell immunity, partial spell reflection, missile dodging, never surprised, burrowing/flying immunity to ground spells, "hit only by creatures of 6 HD or more" (psurlon), electricity strengthening the shambling mound.
