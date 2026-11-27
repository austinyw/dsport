---
type: architecture
title: "Character rules (races, classes, abilities)"
description: "DS1 races, classes, multi/dual-class and ability rules as GemRB's BG2-style chargen tables, written by tools/rules.py; sources, engine mapping and limits."
status: draft
tags: [chargen, rules, classes, races]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T16:30:00Z
sources:
  - id: ds1-manual
    resource: "file:../Dark Sun/Manual.pdf"
    title: "DS1 manual: races, classes (ability requirements, prime requisites), level advancement tables"
  - id: opends-chargen
    resource: "file:ref/opends/docs/reference/chargen-flow.md"
    title: "opends: DS1/DS2 creation pipeline mined from DSUN.EXE"
---

# Character rules (races, classes, abilities)

`tools/rules.py` turns one data spec into GemRB's native chargen tables. `build_game.py` runs it before it writes dialog.tlk, because the tables need strrefs. It writes classes, clskills, races, kitlist, xplevel, xpcap, HPWAR/HPPRS/HPWIZ/HPROG/HPPSI, ability, abracead, abracerq, abclasrq, abdcscrq, abdcdsrq, dualclas, itemuse (2DA), plus class, race and kit (IDS). `python tools/rules.py [DSUN.EXE] [TABLE]` prints them with fake strrefs. Scenario `rule_tables` checks them from GUIScript and from the engine (LevelInClass, Class, Kit, the XP cap). It needs `pre_globals` DS_AREA 1042: the arena opening dialog otherwise blocks queued actions. This follows the user's decision: DS1's options, built the BG2 way ([Port decisions](/decisions/port-decisions.md)).

## Sources
- **DSUN.EXE** (via [opends chargen-flow](/reference/index.md)): the race x class masks, the racial modifiers, and the XP rows (x100, levels 1..20). The race x classA x classB multi-class grid sits at file offset 254736 (576 bytes, the same bytes as DS2's RESOURCE.GFF DATA:1001). Byte `[race-1]*72 + (A-1)*9 + B` is the mask of classes that can still be added; bit `0x80 >> (c-1)` stands for class c, in the creation order Cleric, Druid, Fighter, Gladiator, Preserver, Psionicist, Ranger, Thief. Race order: human, dwarf, elf, half-elf, half-giant, halfling, mul, thri-kreen.
- **Manual**: the ability requirements (abclasrq), prime requisites (dual-class gates) and hit dice.
- Where the two disagree, the exe wins: muls and thri-kreen may be druids (the manual's race pages omit it, its druid page allows it). The half-giant modifiers are +4/-5/+2/-5/-3/-3 (the manual says +4 STR, +2 CON, -2 INT/WIS/CHA). The exe enforces only one class minimum (and a prime of 17); the manual's full lists are used, BG2 style.
- The XP rows have DS1 bugs (the ranger level 16-17 and psionicist level 18-19 thresholds dip below the level before). They are fixed to the 3000 step, as DS2 fixed the ranger row. **Level cap 9** (DS1, exe 0x87be6; user decision 2026-11-26: keep it for DS1): `LEVEL_CAP` in rules.py. xplevel.2da has 9 level columns, so LUCommon never levels past 9. xpcap.2da caps the engine's XP (AddExperience) at the level-9 threshold; a multi-class's shared pool is capped at n x the highest member threshold. BASE keeps all 20 levels for DS2 (cap 15). The scenario checks that AddXPObject on a fighter stops at 250,000.

## Progression (saves, THAC0, spells)
- **Saves** (SAVEWAR/PRS/WIZ/ROG, 20 levels): the exe formula (rules block +0x6c): `base - min(step*(level-1)//100, cap)` per group and category; above level 9 the better of that and the 2e PHB band. This improves more slowly than the PHB (warrior death save 11 from level 7 to 9). Psionicists use SAVEROG. Rows are DEATH, WANDS, POLY, BREATH, SPELL (stat order); LUCommon.SetupSavingThrows reads column index level-1 and keeps the best over the member classes.
- **Racial saves**: dwarves and muls (exe races 2 and 6) get `CON*2//7` on every save: races.2da SAVE = SAVEDWAR (rows = saves, column index CON-1). The exe applies it only when computing the warrior row; GemRB applies the race table to every class (limit). Races without a table carry `-1`: a `*` reads back as the table default `0` and LUCommon then tries to load `0.2da`.
- **THAC0**: `20 - rate*(level-1)//12`, rates priest 8, warrior 12, wizard 4, rogue 6 (psionicist: rogue, as in 2e Dark Sun); a row per classes.2da row, best member wins. So a DS1 cleric reaches 19 at level 3 (smooth), not the PHB's step at 4. LUCommon.SetupThaco only lowers IE_TOHIT.
- **Spell slots**: MXSPLWIZ, MXSPLPRS (= MXSPLDRU) and MXSPLRAN (priest spells from level 8) are the 2e PHB tables, which the DS1 manual matches to level 9. MXSPLWIS is the PHB wisdom bonus, cumulative (the core reads it: GameData::GetBonusSpells).
- Scenario `rule_tables` checks values from each table and runs LUCommon's SetupSavingThrows/SetupThaco/SetupHP on Player1 (dwarf fighter 5 with CON 17; human fighter/cleric 5/5; fighter 9 to 10 gains a flat 3 HP).

## Proficiencies and thief skills (BG2 model, user decision 2026-11-26)
- **Weapons**: 12 proficiencies, one per DS weapon item type (`items.PROF_STAT`, `rules.WEAPON_PROFS`): long sword, short sword, axe, dagger, spear, polearm, blunt, quarterstaff, crossbow, bow, thrown, sling. No fighting styles (DS1 has none). The ITM byte 0x31 holds the BG2 proficiency stat (89+); 0 means BG1-style index 0 = stat 89 (bastard sword), so before this every weapon shared one proficiency. Natural attacks (FIST items) carry 254, which GetProficiency treats as 1 star.
- **weapprof.2da** (darksun is not IsBG2OrEE, so the GUIScripts use offset 0: no BG1 rows): ID = stat, then a column per classes.2da row plus GLADIATOR holding that class's star cap; kitlist PROFICIENCY is the gladiator's column index. Caps: fighter/gladiator 5, ranger 2, others 1; a multi takes its best member; preservers only dagger, staff, thrown, sling (2e wizard list).
- **profs.2da** (2e PHB slots, multi = best of its members): warrior 4 then 1 per 3 levels, priest/rogue 2 per 4, psionicist 2 per 5, preserver 1 per 6. **profsmax.2da**: at most 2 stars at level 1. Penalties stay clskills NO_PROF; the engine uses -4 for creatures whose class is not a PC class.
- **wspecial.2da** (stars: hit/damage/speed) BG2-style +1/+2 at 2 stars up to +3/+4 at 5; **wspatck.2da** (stars x warrior level, -1 = +1/2 attack): 3/2 at level 7, a specialist (2+ stars) 3/2 from level 1 and 2/1 from 7 (2e PHB). Both are engine-read (GameData), not GUIScript.
- **Thief skills**: skills.2da in BG2 layout (FIRST_LEVEL 40, RATE 25, a column per class row containing a thief; clskills THIEFSKILL = SKILLS); DS1 has no detect illusion or set traps, so only PP, OL, FT, MS, HS. The engine adds `skilldex` (rows = the DEX value itself, 0..25: DS Campaign Setting Table XXI for 9..24, below 9 as 9, 25 as 24) and `skillrac` (rows = race.ids names; Table XX, mul included; half-giants and thri-kreen may not be thieves, rows 0; see [Thieving skills](/reference/2e-dark-sun/thief-skills.md)) to the modified skill stats every update (Actor.cpp GetSkillBonus, column order PP OL FT MS HS DI ST).
- **Creatures** ([cre-proficiencies](/tasks/cre-proficiencies.md), [monster-proficiency-levels](/tasks/monster-proficiency-levels.md)): a CRE has no proficiency fields, so `actors.monster_stars` gives each creature opcode-233 effects (Proficiency) by the PC rules for its DS class and level: the initial slots give 1 star per carried weapon, then the wielded one up to 2; each later slot (level // rate) adds a star to it up to the class cap. A weapon left without a slot gets 0 (-4). Classless monsters get 1 star per weapon. Monster CREs are class 0, so GemRB applies wspecial (to-hit, damage) but not wspatck (RefreshPCStats runs only for player classes), and DS attacks per round stay. User decision (2026-11-26): THAC0 rises by the wielded weapon's star to-hit bonus, so monsters hit as often as in DS1; they keep the damage bonus. Harder difficulties should raise monster to-hit ([idea](/ideas/difficulty-monster-tohit.md)). Examples: Arant (fighter 8) 4 stars, THAC0 13 -> 15; arena guard (fighter 3) 3 stars, 18 -> 20. Party members' stars come from chargen or the pregen CREs ([task](/tasks/ds1-party-chargen.md)). Scenario `creature_equipment` checks Arant.
- Scenario `rule_tables` checks the tables per class and that a halfling thief with DEX 18 gets +15 PP and +25 HS from the engine.

## Engine mapping
GemRB has 13 fixed class slots (`isclassnames` in Actor.cpp) and BG2 class IDs 1..21. `levelslotsbg` maps IDs to slots only up to 22.
- Preserver = `MAGE` (ID 1). Fighter 2, cleric 3, thief 4, druid 11 and ranger 12 keep their BG2 IDs.
- Gladiator = a **fighter kit** (kitlist row 1, UNUSABLE/IE_KIT `0x40000`), like BG2's barbarian. DS1 never multi-classes gladiators (the grid has no gladiator pairs), and its XP row equals the fighter's.
- Psionicist = the spare slot `CLASS13` (ID 22, the one ID `levelslotsbg` maps to it). Its row name must be `CLASS13` for `IsClassFromName`; the display name comes from the strref.
- Combos: BG2's IDs where the combo exists (7 F/M ... 18 C/R); every other combo gets an ID from 23 (55 in all). Row-name order sets the level stats (first = IE_LEVEL), so names list warrior, then priest, mage, thief, psionicist. MULTI = the OR of `1 << (ID-1)`.
- Humans cannot start multi-classed (the human grid row is zero) but can dual into any pair. Pairs that only duals reach (cleric/druid, fighter/ranger, druid/ranger) have rows with every race column 0.
- `clskills.2da` row i is class ID i: `HasPlayerClass` needs ID < the row count, and `classcount` comes from it. Unused IDs get `UNUSEDn` rows.
- Start XP (STARTXP): a single class starts at level 3. A multi-class gets n x the highest level-2 XP among its classes (DS1: 2/2, with a class bumped to 3 if the shared pool reaches it).
- itemuse.2da (BG2's) reads classes columns 5 (ID) and 7 (USABILITY), races 3/4, kitlist 6. Base classes and BG2 combos carry BG2 usability bits. Half-giant and mul reuse the gnome and half-orc bits; thri-kreen and the new combos have none yet ([Convert DS items to ITM](/tasks/item-itm-conversion.md) must decide).
- `trigger.ids` gains LevelInClass/GT/LT (0x40E3-5; IWD2's triggers, which GemRB also evaluates for BG2-style classes).

## Limits
- IE_MC_FLAGS has no psionicist "was" flag, so a psionicist cannot dual into another class (dualclas row all 0). A kit cannot be the new class, so nobody duals into gladiator. A gladiator duals as a fighter.
- Shared `GUICommon.IsDualClassed` scans multi bits 1..15 only, so it misses the psionicist (bit 21). The [chargen screens](/tasks/ds-chargen-ui.md) must override it.
- Mul (male only) and thri-kreen (female only) are recorded in races.2da `SEXES`, which no BG2 script reads. The chargen UI enforces it.
- Rolling: DS1 rolls the best of 4 x (4d4+4) plus the racial modifier. abracerq holds the pre-adjustment range 8..20, so BG2's GUICG4 math gives [8+mod, 20+mod]. The roll itself belongs to the chargen UI.
- A kitless PC should have IE_KIT 0: 0x4000 (BG2's TRUECLASS) logs "GetIWD2KitIndex: didn't find kit 16384", because no kitlist row carries it.
- Hit points and CON ([task](/tasks/ds-hp-con-rule.md)): hpconbon.2da has no additive CON hit points, regeneration or fatigue (all 0); MIN_ROLL holds the exe's CON floor (1 up to CON 19, 2 at 20, 3 at 21-22, 4 at 23-25). The core reads its 5 columns by position (OTHER, WARRIOR, MIN_ROLL, REGEN_HP, FATIGUE) and rows from CON 1. Before this task the demo override's empty hpconbon.2da stub was used, so everything read 0. Difference from the exe: LUCommon.SetupHP only applies MIN_ROLL at Difficulty Level >= 3 without "Maximum HP"; at lower difficulty it gives maximum HP. The exe always rolls max(roll, floor). The floor only matters at CON 20+, so the port keeps GemRB's difficulty handling.
