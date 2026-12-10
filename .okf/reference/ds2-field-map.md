---
type: reference
title: "DS2 script object-field map (OBJEX FNFO)"
description: "DS2's GPL object field numbers (obj.f, obj_special(n).f) decoded from OBJEX.GFF FNFO 1-3, with their DS1 (GPLX 1) equivalents and what the translator maps."
status: draft
tags: [ds2, gpl, fields, reference]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
sources:
  - id: objex
    resource: "D:/Downloads/gemrb/games/Dark Sun 2/OBJEX.GFF (FNFO 1, 2, 3)"
    title: "DS2 field table, decoded 2026-12-03"
  - id: opends-gplx
    resource: ref/opends/docs/reference/gplx-field-map.md
    title: "DS1 GPLX 1 field map (the DS1 numbering the translator uses)"
  - id: opends-objects
    resource: ref/opends/docs/reference/object-formats.md
    title: "DS2 combat (2.2), charrec (2.4), mini (2.5), item (4.2) layouts"
---

# DS2 script object-field map

DS1 keeps its field table in GPLDATA `GPLX 1`; DS2 keeps the same design in `OBJEX.GFF`:
- **FNFO 1** (980 bytes): 5 groups x 98 little-endian words, the field's byte offset in each group's record, -1 where absent.
- **FNFO 2** (98 bytes): one type byte per field (DS2's own codes; `gpl.field_types` maps them to DS1's SEARCH codes).
- **FNFO 3**: the five record sizes 23, 49, 66, 15, 23.

Groups: 0 item instance (23), 1 combat (49), 2 charrec (66), 3 item template (15), 4 mini (23). Field 15 (type 12) is the
combat record's pointer to its charrec (DS1's 71), so `.15.x` reads the sheet. DS1's engine also reads a charrec-only
field straight off a combat object (gplx-field-map: field 43); DS2's scripts do the same with 41, 42, 77.

| Field | Record +offset | Meaning (object-formats.md) | DS1 field |
|---|---|---|---|
| 0 | item +0, combat +6, mini +0 | id | 72 |
| 1-12 | item +2..+0x16 | quantity, value, pack, template index (5), charges (7), slot (10), name index (11), flags (12) | |
| 13 / 14 | combat +0 / +2 | current HP / PSP | 67 / 68 |
| 15 | combat +4 | charrec pointer | 71 |
| 16, 17, 4 | combat +8, +0xA, +0xC | ready / weapon / pack | |
| 18, 19 | combat +0xE, +0xF | special attack (monster power code: DSUN.EXE ovr29+0x149 maps it to a `MONS` power id) / defense (resistance code: ovr28+0x1C52 indexes immunity words `DS:0x2588` and halving words `DS:0x25AC`); tables in [Monster defenses](/reference/2e-dark-sun/monster-defenses.md) "DS2 codes in DS2.EXE" | 89 |
| 20 / 21 | combat +0x12 / +0x13 | AC / move | |
| 22 | combat +0x14 | status (1 in 347/352 rows; DS1's condition names, ds2-field-codes) | 73 |
| 23 | combat +0x15 | allegiance (DS2 enum, ds2-allegiance-ea) | 74 (other enum) |
| 24 | combat +0x16 | THAC0 | |
| 9 | combat +0x17, item +0x12, mini +4 | priority | |
| 25 | combat +0x18, template +0xB, mini +0x15 | **flags** (scripts keep bits there, GPL 37) | not Con |
| 26-31 | combat +0x19..0x1E | Str, Dex, Con, Int, Wis, Cha | 23-28 |
| 32, 33 | combat +0x1F, +0x20; mini +0x16 (33) | unknown (combat +31..32 "constant 4") | |
| 34 | combat +0x21, mini +5 | name (16 bytes) | 19 |
| 35 / 36 | charrec +0 / +4 | XP / next XP | |
| 37-39 | charrec +8, +0xA, +0xC | base HP, high HP, base PSP | |
| 40 | charrec +0x10 | legal-class bits (PC bits as DS1's; object-formats adds 0x2000, 0x4000, 0x8000 for classes 9-11) | 17 |
| 41 / 42 / 43 | charrec +0x12 / +0x13 / +0x14 | race (DS1's PC codes; 9+ monsters) / sex (1 male, 2 female) / alignment | 20 / 21 / 22 |
| 44-49 | charrec +0x15..0x1A | Str..Cha | 29-34 |
| 50-52 / 53-55 | charrec +0x1B.. / +0x1E.. | class codes / levels | 35-40 |
| 56-71 | charrec +0x21..0x30 | base AC, move, MR (+0x23 = DS1 +0x29; read by DSUN.EXE ovr28+0x16B5), blows, attacks, damage | |
| 72-76 | charrec +0x31..0x35 | saving throws | 62-66 |
| 77 | charrec +0x36 | allegiance (charrec default) | |
| 78-86 | charrec +0x37..0x41 | save descriptor, tail | |
| 87-97 | template +0..0xA | item template bytes | |

PC-special reads in the shipped GPL (`obj_special(0x25|0x26)`): `.34` 542 (the name in PRINT_STRING), `.0` 218,
`.15.42` 135, `.15.40` 55, `.25` 54, `.32` 52, `.26`..`.31` 67, `.15.41` 15, `.41` 11, `.33` 11, `.42` 6.

## In the translator
`core.fpath(e)` reads every field path; in a DS2 build (`core.GAME`, set by `driver.Ctx`) it gives a DS2 path its DS1
equivalent from `core.DS2_FIELD_DS1` (id 0 -> 72, 26-31 -> 23-28, 34 -> 19, 15.42 and 42 -> 71.21) and any other path
`('ds2', ...)`, which matches no DS1 meaning and stays untranslatable. Before (ds2-gpl-field-map, 2026-12-03), DS2's
`.25` (flags) became a Con test, `.26 > 21` an Int test, `.0` (id) could pass for a door's flags, and the name and sex
reads were untranslatable.

Mapped since ds2-field-codes (2026-12-03):
- **Race** 15.41 / 41 -> 71.20 and **class bits** 15.40 / 40 -> 71.17: DS2's shipped roster (CHARSAVE.GFF CHAR 34-43,
  `pregens.ds2_roster`) stores DS1's codes: race 1 human, 3 elf, 5 half-giant, 6 halfling, 7 mul, 8 thri-kreen (2
  dwarf, 4 half-elf by elimination); class bits 0x40 gladiator, 0x600 ranger/thief, 0x580 preserver/psionicist/thief,
  0x110 druid/psionicist, 0x30 fighter/druid, 0x82 cleric/preserver. The masks DS2 scripts test are DS1's too (0x400
  thief, 0x260 warriors, 0x9F priests and preserver, 0x600, 0x180). The extra bits 0x2000/0x4000/0x8000 of
  object-formats.md are no PC class and no script tests them, so `CLASS_BIT_IDS` serves both games. Race 16
  (mindflayer, one read) matches no PC race, so `== 16` is false.
- **Status** 22 -> 73: DS2's DSUN.EXE holds DS1's condition names (file 0x4E4E9: New, Okay, Stunned, Out Cold, Dying,
  Animated, Petrified, Dead, Gone; the pointer table itself is not decoded), so `> 2` is down or dead as in DS1. Okay tests
  (`!= 1`, `> 1`, `>= 2` = not Okay; `== 1`, `< 2`, `<= 1` = Okay; ds2-status-okay-tests) translate through
  `core.status_formula` as `OR(HPLT(o,1), StateCheck(o,STATE_STUNNED))` or its negation, New counting as Okay (no
  running script sees one); DS1's `< 2` (DS232) shares it.
- **Allegiance** 23 / 77 stay `('ds2', n)`; `core.ds2_allegiance_formula` reads them as the IE side
  `actions.allegiance_ea(a, 'ds2')` writes (`core.DS2_ALLEGIANCE_EA`): `== 7` is `Allegiance(o,EVILCUTOFF)` (8..11 too:
  IE has one enemy side), `== 4` / `== 0` GOODCUTOFF (PCs too), `> 6` / `< 7` exact. Scripts read 77 (60 reads), not 23.
- **SEARCH**: DS2 criteria all use field 0 (the item id, -> 72) with op 4; range 16-18 spans combat words +8..+0xE
  (ready, weapon, pack lists), the whole inventory as DS1's 77-80 (`core.DS2_SEARCH_RANGE`). The range end is
  exclusive (ds2-search-leftovers, 2026-12-03): the SEARCH caller (DS1 `043D:08F8`, DS2 file 0xCE20) takes the end
  offset of the last field as is (a last field 0 gives 1), and the walk (DS1 `0826:0344`, DS2 file 0xFF77, same
  bytes) loops `add si,2; cmp si,[end]; jb`. So 16-17 is the ready list (+8) alone: the worn items. Scripts test it
  only for object 1603 (Boots; GPL 238 "ranger or wears the boots") -> `HasItemEquiped` (party: OR over Player1-4).
  Field 1 is the quantity (-> DS1 82): `SEARCH(who, 16-18, [0 == id, 1 total])` compared with a number ->
  `NumItems[Party][GT|LT]`. Still untranslatable: the 33 assignments of such totals to `lnum` (compared later),
  GPL 24@0x957's `SEARCH(gname[8], ...)` (OTHER set by the caller) and searches for `NUMTONAME(lnum[n])`.
