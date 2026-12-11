---
type: reference
title: "DS1 psionics: PSP pool, costs, regain, starting powers"
description: "How DS1 (DSUN.EXE) runs psionics: the PSP pool of a PC and a monster, the cost and maintenance of each of the 34 powers, the power check, regain on rest, the psionic defence, and the powers a psionicist or wild talent starts with."
status: draft
tags: [ds1, rules, psionics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T14:00:00Z
sources:
  - id: dsun-exe-reference
    resource: "file:D:/Downloads/gemrb/dsport/ref/yuan-ti/.github/instructions/dsun-exe-reference.md"
    title: "DSUN.EXE reference: 'Psionic powers' (~line 2150), 'Character creation' psionic strength (~1395), the AI's psionics (~2289), conditions (~2076), effect handlers (~2382)"
  - id: spell-catalogue-ds1
    resource: "file:D:/Downloads/gemrb/dsport/ref/opends/docs/catalogues/spell-catalogue-ds1.md"
    title: "DS1 spell catalogue, SPIN 139-172 (range, duration, area, target, damage, save, element, condition)"
  - id: opends-chargen-flow
    resource: "file:D:/Downloads/gemrb/dsport/ref/opends/docs/reference/chargen-flow.md"
    title: "opends chargen-flow section 4, Rest (DS1 file 0x8066d)"
  - id: yuan-ti-rules
    resource: "file:D:/Downloads/gemrb/dsport/ref/yuan-ti/engine/src/DarkSun.Game/Characters/CharacterRules.cs"
    title: "yuan-ti CharacterRules (PSP tables, starting powers) and Magic/Spellcasting.cs (MaxPsp, Rest)"
---

# DS1 psionics: PSP pool, costs, regain, starting powers

The rules DSUN.EXE uses for the 34 psionic powers (SPIN 139-172), so the effect, PSP and UI tasks build on one page. Port decision: psionics are faked with innate SPLs and variables ([Port decisions](/decisions/port-decisions.md)); the stubs are `DSPS139.SPL`..`DSPS172.SPL` ([Character rules](/gameplay/character-rules.md)). Monster power choice: [Creature spell and psionic sets](/gameplay/creature-spell-sets.md).

"Our exe" below is `creature_spells.exe_path()` (DS1 `DSUN.EXE`, 611 408 bytes, MZ header 21 504 bytes); file offset = 21 504 + seg × 16 + off. Every byte quoted from it was dumped on 2026-12-05 (psionics-ds1-rules).

## PSP pool (psionic strength points)
Two numbers: the **maximum** in the character record (+0x0C, "base PSP") and the **current** points in the combat record (+2). A spent power lowers the current points only (exe reference, "Using one").

**PC maximum** (`8E77:0162`, exe reference "Character creation"; yuan-ti `Spellcasting.MaxPsp`):
- Constitution, Intelligence and Wisdom of 15 or more each add a table entry indexed by score − 15. In our exe the tables are at `38D4:012B` (file 254 571) onward, 8 bytes each:
  - Con: 0 1 2 3 4 5 6 7 (Con 15..22)
  - Int: 0 1 2 3 4 5 6 0 (Int 15..22)
  - Wis: 20 22 24 26 28 30 32 34 (Wis 15..22)
  - Wis per psionicist level: 0 1 2 3 4 5 6 7 8 8 10 10 (Wis 15..26)
  - A score past 22 reads on into the next table (8-byte tables, no bound check): Con 23-25 read Int's 0 1 2, Int 23-25 read Wis's 20 22 24, Wis 23-25 read 0 1 2. Wisdom under 15 adds nothing, so a Wis-14 character has no base points.
  - yuan-ti cites these tables at `38D4:011C/0124/012C/0134`; in our exe those addresses hold other bytes and the same four tables start 0x0F later. The values agree with yuan-ti's `CharacterRules` lists.
- A **psionicist** adds (10 + the Wis-per-level entry) for each psionicist level after the first.
- **Anyone else** adds 4 × its level, but only at the end of a fight, not at creation. The level is `6868:013F` (file 0x5E85F; segment 6868 is file 0x5E720): a human (record +0x18 = 1) takes its first slot's level (+0x24), which for a dual-class is the **new** class (dualling puts it in the first slot), else the highest of its slots. So a dual counts its current class only (yuan-ti's "first class" means that slot, not the class it started in). The port (`DSPsionics._levels`) drops the class its `IE_MC_FLAGS` MC_WAS bit names (task ds1-psp-max-vs-formula).
- Recomputed at creation (`6ECD:06B9`) and for every member at the end of every fight (`8E77:08A6`); the recompute only raises the maximum and adds the rise to the current points. The base Wis bonus (`8E77:0162`, file 0x873B2; the 8E77 segment is file `seg*16 + off - 0x7520`) checks the member's Wis >= 15 but reads the table entry for the Wis of the record the far pointer `DS:11A0` holds: the **selected member's** stats record (`[0x1665] + selected * 0x3A`, selected = `0348:025B`; the character screens set it, file 0x6C200 0x703F9 0x857B9 0x85FB6) or, during creation, the creation buffer `0338:008F` (file 0x65C62). The per-psionicist-level Wis entry reads the member's own Wis. A DS1 bug the port does not copy (the maximum would depend on who was selected when the fight ended): `MaxPSP` uses the member's own Wis.
- Check: opends `edit-ds1-party.md` shows Gerakis (Con 22, Int 13, Wis 15, XP 4000, not a psionicist) with max PSP 27 = 7 (Con) + 20 (Wis), the creation value without the level part.

**Monster pool**: the record's `psp` (`extract/ds1/records/monsters.json`), the combat record's +2 when the fight starts (yuan-ti `Combatant.cs` reads the stored field, else the record). 39 DS1 records have PSP > 0 (Psurlon Adept 400, Aposs and Dagolar 220, Djinn and Psurlon 200, Psionicist 110, Screamer Beetle 60, Daggoran 30, ...); the 22 with a psionic set are the ones that use powers. A monster's power rank is 1.

## Regain
- **Rest** refills the current points to the maximum (DS1 rest handler, file 0x8066d: "heals hp/psp to base"; opends chargen-flow section 4; yuan-ti `Spellcasting.Rest` sets spent to 0). Rest = GPL REQUEST 1 / 4, the fire pits, and the engine's 8-hour rest. No rest during combat.
- **End of fight**: only the maximum's rise (above) is added; nothing else comes back.
- No regain over time or per round was found in the exe reference.
- An item or effect can restore points: power/stat 249 "RESTORE PSIONIC STRENGTH POINTS" (2d6), and GPL 49 fills a member's points (`.68 = .71.45`, exe reference object fields).

## Using a power (`6698:0280`)
1. **Cost** = the power record's initial cost (`3FB9:0000 + 8 × (power − 139)`, byte +1), except Enhanced Strength: (24 − Str) × 2, and Domination / Mass Domination: by the target's level, below 6: 3, below 11: 8, below 16: 13, else 18. Not enough current points: message 0x612 and nothing happens.
2. **Power check** (`6698:0CED`): score = ability + modifier + rank − 1, where ability and modifier come from the record's byte +0 (low 3 bits the ability, Str..Cha; high 5 bits a signed modifier) and rank is the member's rank in that power (1 when learned, +1 per extra learning from an item or level-up study, at most 30; saved as `PSPP`; a monster's 1). Roll d20 ≤ score succeeds; 20 always fails, 1 always succeeds. The roll is kept (`DS:47F0:0076`) for the defence below.
3. **Failed check**: pays half the cost. **Success**: pays the full cost, then the effect (effect 0x8A + power, `7D80:0000`).
4. **Synaptic Static** (condition 30): its holder can use no power; anyone else must pass d20 ≤ its rank, and the holder's d20 must be over Int + Synaptic Static's modifier + the holder's rank − 1 or under the user's roll, else message 0x626.
5. **Maintenance** (byte +2, 99 = none): a party member's power with a maintenance cost stays up; each round `6698:04C7` casts it again and takes the maintenance, or drops it and ends its effects when the points run out. Maintenance 0 (the defence modes) stays up for free.
6. Casting rules shared with spells: only the active member can use one, and being hit this round blocks it ("YOU WERE HIT", exe reference "Casting").

## Psionic defence and saves
- An effect whose element is psionic (0x400) alone (Psychic Crush, Ego Whip, Id Insinuation, Psionic Blast, Domination, Mass Domination: catalogue `fx` 0x0400) goes through the psionic defence (`6698:0E68`): defence = Wis − 7; a party member's best defence mode that is up (record +5 = 254) if its rank + cost ÷ 2 is better and it can pay that cost again now (it pays); a monster's first-class level if better; at least 1. Two rolls of 1..defence that are both over the attacker's kept check roll resist the power.
- The attack-mode byte (+5: 0 Psychic Crush, 1 Ego Whip, 2 Id Insinuation, 3 Psionic Blast) is never compared with the defence mode: a defence mode works only as a kept-up power that raises the defence number.
- **The defence comes first, then the save** (traced in our exe, task [psionics-ds1-record-fields](/tasks/psionics-ds1-record-fields.md); segment `80F5` is at file 0x78BA0 with yuan-ti's offsets unchanged). The resistances routine (`80F5:28F2`, file 0x7B492) returns percent 0 when the element is exactly 0x400 and the defence (a far call through the overlay stub `04F8:0089`) resists (file 0x7B59C). The magic-resistance step (`80F5:161F`) then returns 1 (file 0x7A245 → 0x7A1F0), and the apply routine (`80F5:0079`) skips the rest of the effect (file 0x78D96 → the end at 0x78FAA): no save, no damage, no condition. A power that gets past the defence goes on to the save (`80F5:0ED1`, file 0x79A71, called at 0x78DB0). That routine returns "not saved" without a roll when the record's save byte (+0x18) has bit 0 clear. So Psychic Crush (save 0x21: allowed, poison) and Psionic Blast (0x21) roll a save after the defence: a saved Psychic Crush does half of its 1d8 (flags 0x4010, no 0x8000), and a saved Psionic Blast skips its handler. Domination and Mass Domination (0xA1: allowed, spells) also roll one. Ego Whip and Id Insinuation (0xA0) get no save: only the defence stops them.
- An effect with any other element uses the catalogue's save column (save category "poison" = kind 1, "spells"); a psionicist gets +2 on saves against effects with flags 0x06 (exe reference spell record flags); Mind Bar adds 75 to magic resistance against mind spells.

## Who knows which powers
- **Wild talent** (every PC who is not a psionicist): picks a discipline at creation (`WIND` 3012), then `6ECD:1871` (at creation and for each member when a game starts) forgets every power and teaches four of that discipline plus Mind Blank (169), rank 1. Table `38D4:0006`, 11 bytes per discipline, value + 139, 0xFF = empty (dumped from our exe):
  - Psychokinesis: 139 Detonate, 142 Ballistic Attack, 143 Control Body, 144 Inertial Barrier, 169
  - Psychometabolism: 147 Life Draining, 150 Biofeedback, 156 Graft Weapon, 155 Flesh Armor, 169
  - Telepathy: 162 Superior Invisibility, 164 Ego Whip, 170 Psionic Blast, 166 Intellect Fortress, 169
- **Psionicist**: by psionicist level from `38D4:001C + 11 × level` (dumped from our exe): level 1 139, 147, 162, 144, 169; level 2 139, 147, 162, 144, 170, 142, then four empty slots and 169 in slot 11 (so level 1's list plus 170 and 142); level 3 139, 142, 143, 147, 150, 156, 162, 164, 170, 144, 169. Row 0 (`001C`) is the telepathy wild-talent row.
- **How the routine reads the table** (our exe file 0x66CF1, image 0x618F1; yuan-ti `6ECD:1871`): it takes the psionicist level from the first class slot whose code is 0x0C (record +0x21 + i, level +0x24 + i, i < 3), forgets powers 0-33, then reads all 11 slots of the row (`imul bx, 0x0B` + slot, `mov al, es:[bx+1C]` or `[bx+6]` for the wild-talent row, `cbw`): a 0xFF byte (−1) is skipped and the loop goes on to slot 11, so level 2 keeps 169. The level is not clamped: a level of 4 or more would read on into the new-character template at `38D4:0048`. A new character starts at 3000 XP, and the psionicist needs 2200 / 4400 XP for levels 2 / 3 (exe reference "Level check"), so a new single-class psionicist is level 2: the level-3 row only matters if a member's level is higher when a game starts.
- **Level-up**: each psionicist level gives one pick in `WIND` 17501 "PICK A PSIONIC POWER" (`8CCC:0A0E`): a new power of any discipline at rank 1, or a known one a rank higher (below 30). Leaving with picks left forfeits them.
- **Items** (`RDFF` 1400-1499, `91F7:03D0`): teach a power at rank 1 or raise a known one a rank; no class, discipline or count check.
- The port's pregens currently give one wild talent / three psionicist powers ([Character rules](/gameplay/character-rules.md)), not this rule; DS2's roster (5 / 18 powers) does follow it.

## The 34 powers
Discipline, score, cost and maintenance: our exe's power records (`3FB9:0000 + 8 × (id − 139)`; discipline byte +3 low bits 0 PK, 1 PM, 2 T; 0x40 science; 0x80 defence mode). Range, duration, area, target and condition (`eff`): the DS1 catalogue rows, checked against our exe's spell records (file 0x41F70 + 0x20 × (id − 1), the record yuan-ti points at as `3CB4:0037` minus 7: range word +1, range per level +3, duration dice +4, area word +9, area per level +0x0B, target +0x0C, flags +0x11, condition +0x19, element +0x1A, save +0x1F). All 34 match the catalogue's range, area and target, and every power's range per level and area per level is 0: no power reaches further or wider with level. Range: the word × 4 = sixteenths of a cell (`8BEB:07F3`), −1 = 8 sixteenths (every self power has it), −2 = a short reach of 28 sixteenths (the touch powers). Target: 3 touch, 4 a creature, 7 self. Duration "0d1 rounds" = instant; "indefinite" = kept up by maintenance. Condition numbers: exe reference "Conditions".

| id | power | disc. | score | cost | maint. | range | duration | area | target | effect |
|---|---|---|---|---|---|---|---|---|---|---|
| 139 | Detonate | PK sci | Con−3 | 18 | - | 180 | instant | 1 | 4 | damage (catalogue 0d1), plus effect 196 and breaks an item (handler table) |
| 140 | Disintegrate | PK sci | Wis−4 | 40 | - | 150 | instant | 1 | 4 | 10 000 damage, the no-save handler `0D32`; element poison+magic 0x8200 |
| 141 | Project Force | PK sci | Con−2 | 10 | - | 200 | instant | 1 | 4 | 1d6 damage |
| 142 | Ballistic Attack | PK | Con−2 | 5 | - | 90 | instant | 1 | 4 | 1d6 damage |
| 143 | Control Body | PK | Con−2 | 8 | - | 200 | 5 rounds | 1 | 4 | Charmed (10), save vs poison |
| 144 | Inertial Barrier | PK | Con−3 | 7 | 5 | self (−1) | kept up | 1 | 7 | Prot Missile (28) |
| 145 | Animal Affinity | PM sci | Con−4 | 15 | 4 | self (−1) | kept up | 1 | 7 | Animal Affinity (61): first attack at least 1d10 |
| 146 | Energy Containment | PM sci | Con−2 | 10 | - | self (−1) | kept up | 1 | 7 | Prot Energy (37) |
| 147 | Life Draining | PM sci | Con−3 | 11 | - | reach (−2) | instant | 1 | 4 | 1d6 damage, the caster gains them as Extra Hit Points (69) |
| 148 | Absorb Disease | PM | Con−3 | 12 | - | reach (−2) | instant | 1 | 3 | the caster takes the target's disease (then falls into the Strength / Adrenalin handler case) |
| 149 | Adrenalin Control | PM | Con−3 | 8 | 4 | self (−1) | kept up | 1 | 7 | Adrenalin Control (66) +1d6 Str |
| 150 | Biofeedback | PM | Con−2 | 6 | 3 | self (−1) | kept up | 1 | 7 | Biofeedback (4): AC −1 |
| 151 | Body Weaponry | PM | Con−3 | 9 | 4 | self (−1) | kept up | 1 | 7 | Body Weaponry (62): first attack 2d4 |
| 152 | Cell Adjustment | PM | Con−3 | 5 | - | reach (−2) | instant | 1 | 3 | heal 2, ends Diseased (eff −13) |
| 153 | Displacement | PM | Con−3 | 6 | 3 | self (−1) | kept up | 1 | 7 | Displacement (58): AC −2 |
| 154 | Enhanced Strength | PM | Wis−3 | (24−Str)×2 | 8 | self (−1) | kept up | 1 | 7 | Strength Enhanced (63) |
| 155 | Flesh Armor | PM | Con−3 | 8 | 4 | self (−1) | kept up | 1 | 7 | Flesh Armor (59): AC at most 10 − level |
| 156 | Graft Weapon | PM | Con−5 | 10 | 1 | self (−1) | kept up | 1 | 7 | Graft Weapon (49): +1 to hit |
| 157 | Lend Health | PM | Con−1 | 4 | - | reach (−2) | instant | 1 | 3 | a = min(target's missing HP, caster's HP − 5) moves from caster to target |
| 158 | Share Strength | PM | Con−4 | 6 | 2 | reach (−2) | kept up | 1 | 3 | a = min(24 − target Str, (caster Str − 3) ÷ 2): target Borrowed (64) +a, caster Lent (65) −2a |
| 159 | Domination | T sci | Wis−4 | by level (3/8/13/18) | - | 90 | 5 rounds | 1 | 4 | Charmed (10); psionic defence, save vs spells |
| 160 | Mass Domination | T sci | Wis−6 | by level | - | 120 | 10 rounds | 1 (one target: the record's first byte 0x14 has purpose bits 0-1 = 0, against a creature; it is not an area) | 4 | Charmed (10); psionic defence, save vs spells |
| 161 | Psychic Crush | T sci | Wis−4 | 7 | - | 150 | instant | 1 | 4 | 1d8 damage; attack mode 0; psionic defence, then save vs poison for half |
| 162 | Superior Invisibility | T sci | Int−5 | 5 | 5 | self (−1) | kept up | 1 | 7 | Invisible (23) |
| 163 | Tower of Iron Will | T sci, defence | Wis−2 | 6 | 0 | self (−1) | kept up | 12 | 7 | defence mode |
| 164 | Ego Whip | T | Wis−3 | 4 | - | 120 | 1d4 rounds | 1 | 4 | Can't Attack (33); attack mode 1; psionic defence |
| 165 | Id Insinuation | T | Wis−4 | 5 | - | 180 | 1d4 rounds | 1 | 4 | Paralyzed (34); attack mode 2; psionic defence |
| 166 | Intellect Fortress | T, defence | Wis−3 | 4 | 0 | self (−1) | kept up | 36 | 7 | defence mode |
| 167 | Mental Barrier | T, defence | Wis−2 | 3 | 0 | self (−1) | kept up | 1 | 7 | defence mode |
| 168 | Mind Bar | T | Int−2 | 6 | 4 | self (−1) | kept up | 1 | 7 | Mind Bar (32): +75 magic resistance against mind spells |
| 169 | Mind Blank | T, defence | Wis−7 | 0 | 0 | self (−1) | kept up | 1 | 7 | defence mode (free) |
| 170 | Psionic Blast | T | Wis−5 | 10 | - | 60 | instant | 1 | 4 | if not saved (vs poison, after the psionic defence), down to a fifth of its HP; attack mode 3 |
| 171 | Synaptic Static | T | Int−4 | 15 | 10 | self (−1) | kept up | 1 | 7 | Synaptic Static (30): see "Using a power" step 4 |
| 172 | Thought Shield | T, defence | Wis−3 | 1 | 0 | self (−1) | kept up | 1 | 7 | defence mode |

The score byte's ability for Enhanced Strength is Wis (4), not Str.

## Port effects (the DSPS SPLs)
`pregens.py` writes each power as an innate SPL `DSPS<id>.SPL` (type 4, level 1, one header). A power in `tools/spells.py` `PSIONICS` (game `'psi'`) gets its effects through the spell machinery (`spells.spl(sid, ..., 'psi', build)`: range from the table, the DS1 hit visual and sound of its power record in a DS1 build, the area projectile from the built game's `projectl.ids`); any other is still a stub without effects. The SPL holds the effect only: the PSP cost, power check and psionic defence are for [psionics-psp-pool](/tasks/psionics-psp-pool.md) and [psionics-use-ui](/tasks/psionics-use-ui.md). A kept-up power lasts an hour until maintenance is ported. Ported (task [psionics-effects-psychokinesis](/tasks/psionics-effects-psychokinesis.md), scenario `psionics_psychokinesis`):
- **139 Detonate**: its handler's effect 196 (shrapnel, 1d10 bludgeoning, no save, area 40) as a 1d10 crushing burst `DSPB040` on the target; range 135. Breaking the target's most breakable item (`80F5:1F4B`) stays unported (task psionics-pk-detonate-break-missile-stop, 2026-12-11): the item is chosen at the hit by a per-item value (record +0x10 below 6, lowest first, broken when 1d20 < 15 − its bonus), and no GemRB opcode picks an item that way: `Item:Remove` (112) and `Item:RemoveInventory` (123) need a fixed resref, `DrainItems` only drains charges, `DropWeapon` drops rather than breaks. It needs a script hook (proposed task `psionics-detonate-break-item-script`).
- **140 Disintegrate**: 10 000 magic damage unless saved (GemRB save vs death = DS vs poison); range 112.
- **141 Project Force**, **142 Ballistic Attack**: 1d6 crushing, no save; range 150 / 68.
- **143 Control Body**: opcode 5 charm for 5 rounds, save vs death (DS vs poison) negates; range 150.
- **144 Inertial Barrier**: on the caster for an hour, Protection from Missiles (28) as opcode 83 (Protection:Projectile) with param2 200, the projectile every port ranged weapon fires (`spells.WEAPON_PRO`, task psionics-pk-detonate-break-missile-stop, scenario `psionics_inertial_barrier`). GemRB gives a weapon attack's damage effect the weapon header's projectile and resists any effect whose projectile has an opcode 83 on the target (`EffectQueue` "Resisted by projectile"), so every missile hit does nothing; melee (no projectile) still hurts. Before 2026-12-11 the ITM ranged headers had projectile field 2, which named projectl.ids row 1, the first area projectile `DSPB040`: every missile hit as a 120 px burst. Now they name row 200 `DSPWEAPN`, a plain single-target PRO (`spells.weapon_pro`: type 2, speed 20, no BAM).

Psychometabolism (task [psionics-effects-psychometabolism](/tasks/psionics-effects-psychometabolism.md), scenario `psionics_psychometabolism`; condition rules from yuan-ti `CombatRules.cs`, `Battle.Effects.cs`, `Battle.Attacks.cs`). Kept-up powers last an hour; the touch powers have the short reach (range 5). `spells.py` `on_caster` puts an effect on the user (SPL feature target 1), and `rolled` gives a value no opcode can dice (Strength) one copy per face in its own band of GemRB's 0-99 effect roll:
- **145 Animal Affinity** / **151 Body Weaponry**: DS sets the natural attack's damage to at least 1d10 / 2d4; GemRB has no natural-attack dice, so +4 / +3 damage (opcode 73, the average gain over a fist's 1d2) on every attack, armed or not.
- **146 Energy Containment**: Prot Energy (37) stops fire, cold, electricity and magic damage: 100% resistance to each (opcodes 28-31).
- **147 Life Draining**: 1d6 magic damage, no save; the user gains 1d6 maximum and current HP (opcode 18) for 600 rounds, like Aid's Extra Hit Points (69). DS gives the user the damage done; GemRB rolls the user's queue on its own, so the gain is a second 1d6.
- **148 Absorb Disease**: ends the target's disease (opcode 79). The user catching it is not ported (an SPL cannot ask whether the target has one), nor the handler's 1d6 Strength after it (a DS bug, yuan-ti `Fixes.NoStrengthFromAbsorbDisease`).
- **149 Adrenalin Control**: Strength +1d6 (`rolled`, opcode 44).
- **150 Biofeedback**, **153 Displacement**: AC −1 / −2 (opcode 0).
- **152 Cell Adjustment**: heals 2 and ends disease (opcodes 17, 79).
- **154 Enhanced Strength**: Strength 24 (opcode 44 set; DS floors it at 24).
- **155 Flesh Armor**: AC at most 10 − level (opcode 0 type 16, one header per level 1-9).
- **156 Graft Weapon**: +1 to hit (opcode 54).
- **157 Lend Health**: DS moves min(target's missing HP, user's HP − 5); an SPL cannot read either, so a fixed 5 HP (target +5, user −5 with opcode 17; a user at 5 HP or less can drop to 0).
- **158 Share Strength**: DS a = min(24 − target Str, (user Str − 3) ÷ 2), target +a, user −2a; a fixed a = 3 (target +3, user −6 Strength).

Telepathy (task [psionics-effects-telepathy](/tasks/psionics-effects-telepathy.md), scenario `psionics_telepathy`; rows of yuan-ti `SpellRules.Default.cs`, handlers in `Battle.Effects.cs`). The psionic defence DS rolls before the save of the psionic-element attacks (159-161, 164, 165, 170; see "Psionic defence and saves") is not ported: the SPLs keep DS's save only ([psionics-psionic-defence](/tasks/psionics-psionic-defence.md), proposed). Kept-up powers last an hour; all but the attacks are on the user:
- **159 Domination** / **160 Mass Domination**: opcode 5 charm for 5 / 10 rounds, save vs spells negates; range 90 / 120. Mass Domination's record has area 1 too: one target.
- **161 Psychic Crush**: 1d8 magic damage, save vs poison (GemRB death) for half; range 150.
- **162 Superior Invisibility**: Invisible (23), the Invisibility spell's condition, which attacking ends: opcode 20 type 0.
- **164 Ego Whip**: Can't Attack (33) 1d4 rounds, no save: opcode 39 sleep that damage does not wake (as Stinking Cloud); range 120. The 1d4 is `rolled` (one band a duration).
- **165 Id Insinuation**: Paralyzed (34) 1d4 rounds, no save: opcode 109 (as Blood Flow), `rolled`; range 180.
- **168 Mind Bar**: DS adds 75 to magic resistance against mind spells (flags 0x26). GemRB has no resistance by kind: a 75% band at the cast gives opcode 101 immunity for the hour to the port's mind opcodes 5, 24, 76, 128, 175 (charm, panic, feeblemind, confusion, hold), Domination's charm included, which DS's flags leave out.
- **170 Psionic Blast**: unless saved vs poison, hit points to a fifth of the maximum (handler `lost = HP − max·2/10`): opcode 17 mode 2 sets HP to 20% of the maximum; range 60. A target already below that is raised to it (what DS's negative Hurt does is not traced).
- **163 Tower of Iron Will**, **166 Intellect Fortress**, **167 Mental Barrier**, **169 Mind Blank**, **172 Thought Shield** (the defence modes) and **171 Synaptic Static**: DS gives them no condition (Synaptic Static's condition 30 is read only by the power check); they act only through the psionic defence and the power check. Until those are ported, each sets a marker on the user for the hour, `SCRIPTINGSTATE<n+1>` = 1 (opcode 282, p2 = n; `spells.py` `PSI_MARK`: 163 → 1, 166 → 2, 167 → 3, 169 → 4, 171 → 5, 172 → 6), for [psionics-psionic-defence](/tasks/psionics-psionic-defence.md) and [psionics-power-check-maintenance](/tasks/psionics-power-check-maintenance.md) to read.

## Port pool (DSPsionics.py)
Task [psionics-psp-pool](/tasks/psionics-psp-pool.md), 2026-12-07. `gemrb/GUIScripts/darksun/DSPsionics.py`, installed by `Game.EnterGame`, runs one 250 ms timer over the party:
- **Storage**: the current points in the PC's base `IE_XPVALUE`, packed `(offset + 128) << 21 | 1 << 20 | max << 10 | current` (10 bits each; the whole value stays under 2^29: GemRB keeps a stat under 1e9, so a value with bit 30 set came back as `0x3B......`) (a saved CRE V1.0 dword; a party member never awards kill XP, `Actor::ProcessKillXP` returns for `InParty`). 0 means not set up yet: the pool starts full. A rise of the maximum adds the rise to the current points, as DS1's recompute does.
- **Maximum**: the formula above from Con, Int, Wis and the levels (`MaxPSP`). The port counts a non-psionicist's 4 × level from the start, not from the end of the first fight.
- **Stored maximum** (ds1-default-party-psp): a pregen with `psp` (parties.txt; dspregen.2da `PSP`, 0 = none) gets `SetMaxPSP` from SetupGame.py, kept as an offset from the formula in bits 21-28 of the same `IE_XPVALUE` (biased by 128, so -128..127), so a later rise of the formula still adds to it. DS1's default party needs it: the captures' 39 52 31 37 against the formula's 39 47 43 43 (offsets 0 +5 -12 -6 then; 39 47 35 43 and 0 +5 -4 -6 since the dual fix). Traced (ds1-psp-max-vs-formula): the captures are the end-of-fight recompute with Gerakis selected (Wis 15, bonus 20): Gerakis 7 + 0 + 20 + 4×3 = 39, Cermak 4 + 3 + 20 + 4×1 (preserver, his current class) = 31, Cilla 2 + 3 + 20 + 4×3 = 37, K'Ratchek 4 + 1 + 20 + (10 + 4)×1 = 39 below her record's 52, which the recompute keeps (it only raises). Her 52 has no rule (the honest formula gives 47; the record was set so). The offsets stay: they are the selected-member bug and K'Ratchek's record, which a custom party does not have.
- **Cost**: `DSPSION.2DA` `COST` / `MAINT` (maintenance −1 = none), read by `tools/pregens.py` `psi_costs` from the DS1 power records (asserted against this page's table); Enhanced Strength (24 − Str) × 2; Domination and Mass Domination 3 (their cost by the target's level needs the target, which the timer does not know). DS2 has the same costs and maintenances: its DSUN.EXE holds them as 3-byte records (byte 0 the power check's ability and modifier packed as DS1's byte +0, all 34 equal DS1's (psionics-power-check-maintenance, 2026-12-10), +1 cost, +2 maintenance, 99 = none) at `426F:0000` (file `0x478F0`, header `0x5200`) + 3 × (id − 139), for powers 139-172 (DS2 SPIN 236-269); `psi_costs('ds2')` reads them there, so the DS2 build needs no DS1 install ([ds2-psionic-costs](/tasks/ds2-psionic-costs.md), 2026-12-10; all 34 pairs equal DS1's).
- **Spend and refuse**: each known power keeps one depleted memorized copy (the sentinel) plus one ready copy while the current points pay its cost. A ready copy that turns depleted was cast: its cost comes off, and the ready copy comes back only if the pool still pays for it. Otherwise the power has no ready copy, so `Spell`/`SpellRES` and the action bar cannot use it, and `DSPSPOOL.2DA` `NO_PSP` ("Insufficient PSPs", DS1's message 0x612, DSUN.EXE file 0x48f72 "Insufficient psps") is shown.
- **Regain**: every DS rest (fire pits `RestParty()`, the Rest button, inn rooms) goes through `Game::RestParty` → `Actor::Rest` → `Spellbook::ChargeAllSpells`, which readies the sentinel: more ready copies than the module left means a rest, and the pool refills to its maximum.
- **Why a sentinel**: GUIScript's `MemorizeSpell` always readies an innate and cannot deplete one; only the `RemoveSpellRES` action depletes, and `GemRB.ExecuteString` queues it in front of the actor's actions (it waits behind a walk or a dialog). So readying and removing copies is immediate, and only making the sentinel (first sight, after a rest) waits: the power is "pending" until it shows, and a cast of that power in that window is not charged.
- **A refused `SpellRES` is not refused at once**: within a round of the last cast it waits out GemRB's aura cooldown in the action queue, and casts if a rest readies the power meanwhile (`gemrb-facts.md`, SpellCore aura entry). `psionics_psp_pool` waits for `ObjectActionListEmpty(Player1)` and the engine's "aborting cast" line before it rests (baseline-regression-2026-12-10-1: it began failing on main once psionics-effects-psychometabolism made Flesh Armor and Biofeedback real self-target powers; which timing change let the queued cast through was not bisected).
- **Power check** ([psionics-power-check-maintenance](/tasks/psionics-power-check-maintenance.md), 2026-12-10): `DSPSION.2DA` `ABILITY` (0 Str .. 5 Cha) and `MOD` from the power record's byte +0 (`psi_costs`, both games); score = that ability + `MOD` (every rank is 1: the port has no ranks yet). The timer sees a cast only after GemRB applied it, so the d20 is rolled ahead per power and kept until the power is used, checked against the current score each pass: while it fails, the power's ready copy is its **fail variant** `DSPS<id>F` (`pregens.psi_fail_spl`: the same SPL with every ability's and the casting effect count zeroed, so the same name, icon, target and projectile; learned when needed, `LearnSpell` readies an innate, and forgotten with `RemoveSpell` when not, since GUIScript can only memorize a known spell) and DSPS<id> keeps only its sentinel (the action bar lists ready copies only, `Spellbook::GenerateSpellInfo`). Casting the variant pays half the cost (`cost // 2`). The d20 is `GemRB.Roll`. The GemRB var `DSPsiCheck` forces it: 1 every check passes, 2 every check fails; DSHarness sets it from the scenario's `psi_check` (default 1), so other scenarios' casts and known-power counts stay fixed. Rejected: innate spell failure (`IE_SPELLFAILUREINNATE`, rolled in `Scriptable::CanCast` after the depletion: a fail would pay but it is one chance per caster, not per power) and removing the effects after the cast (the timer does not know a targeted power's target).
- **Maintenance**: a power with `MAINT` > 0 cast with a passed check is kept up (`_kept`): each round (6 s of `GemRB.GetGameTime`) while effects from its SPL are on the caster (`GemRB.CountEffects(pc, "", -1, -1, "", spl)`), `MAINT` comes off; when the pool cannot pay, `GemRB.RemoveEffects(pc, spl)` ends them. Effects gone (expired after the SPL's hour, dispelled) end the upkeep. A kept-up power seen up on the first pass (a loaded game) is kept up from then. A jump of game time (a rest) charges one round, not each round slept. Share Strength's drop ends only the caster's half (its target's is not known).
- Scenarios `psionics_psp_pool` (check forced to pass, no maintenance) and `psionics_power_check`. Not yet: the psionic defence, monsters' pools, ranks.

## Monster use (AI)
Once a round a monster with a psionic set (record +0x46) draws one of the set's 10 bytes at random and uses that power when the target is in sight, within range (`8BEB:0850`) and the cost (`6698:0C2A`) is no more than its current points, which pay it (exe reference "The AI", step 4, after the spells). Sets: [Creature spell and psionic sets](/gameplay/creature-spell-sets.md).

**Port** ([creature-psionic-use](/tasks/creature-psionic-use.md), 2026-12-10), DS1 only:
- `actors.py` gives each of the 22 monsters with a set and PSP its set's powers (`creature_spells.psionic_powers`: one memorised innate copy of each `DSPS<id>`) and a GENERAL-slot (CRE 0x260) script `DSPI<set><psp:03>` (13 of them, `ActorBuilder.psi_script`) whose first pass sets LOCALS `DSPSET` (the set) and `DSPSP` (the pool = record PSP) and `Continue()`s into DSCOMBAT. The pool is a LOCALS variable, not `IE_XPVALUE` (a monster's is its kill XP).
- `DSCOMBAT` (`dscombat.psi_blocks`): with `DSPSET` > 0, an enemy seen, the cast timer expired and no set spell memorised (DS tries spells first), it draws `DSPSI` = 2..11 (`SetGlobalRandom` dice form) and ends the pass; then the block of the drawn slot's power runs if `DSPSP` pays: `StopMoving()`, `SpellNoDecRES("DSPS<id>", nearest enemy | Myself for self powers)` (spends no copy), then `DSPSP` −= cost, GLOBAL `DSU<id>` and `DSUSES` += 1. Life Draining (reach) only with the enemy in reach (`Range` 4). An unusable draw is dropped (a last block clears `DSPSI`).
- Costs: `dscombat.PSI_COST` (checked against `pregens.psi_costs` by `--selftest`); Enhanced Strength (24 − Str) × 2 by `CheckStat(Myself,n,36)` (STR is not on the BAF compiler's ids path, so the stat number); Domination / Mass Domination by the nearest enemy's level (`LevelLT` 6 / 11 / 16).
- Not ported: the power check (DS pays half on a failed check), the psionic defence, the range test (SpellNoDecRES walks into the SPL's range like the spells' SpellRES), DS's random target (the port's is the nearest enemy).
- Scenario `creature_psionic_psurlon`: a hostile Psurlon (D1C00163, set 8, PSP 200) used Id Insinuation and Inertial Barrier in its first 15 s and no power outside set 8; with its pool set to 0 it used none in 25 s.
- **Invisible monsters** ([creature-psionic-invisible-stall](/tasks/creature-psionic-invisible-stall.md), 2026-12-11): every DSCOMBAT block tests `Detect(NearestEnemyOf(Myself))` (`dscombat.SEE_ENEMY`), not `See(...)`: GemRB's `See()` drops an invisible sender's own `Myself`, so after its own Superior Invisibility (162) a monster never drew, used a power or attacked again. Scenario `creature_psionic_invisible`: the Psurlon made invisible uses 2 powers within 40 s (2 runs, about 20 s each); `creature_psionic_psurlon` expects at least 2 uses again (4 of 4 runs).