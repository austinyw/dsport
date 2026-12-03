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
| 18, 19 | combat +0xE, +0xF | special attack / defense | 89 |
| 20 / 21 | combat +0x12 / +0x13 | AC / move | |
| 22 | combat +0x14 | status (1 in 347/352 rows; codes not checked against DS1's) | 73? |
| 23 | combat +0x15 | allegiance (DS2 enum, ds2-allegiance-ea) | 74 (other enum) |
| 24 | combat +0x16 | THAC0 | |
| 9 | combat +0x17, item +0x12, mini +4 | priority | |
| 25 | combat +0x18, template +0xB, mini +0x15 | **flags** (scripts keep bits there, GPL 37) | not Con |
| 26-31 | combat +0x19..0x1E | Str, Dex, Con, Int, Wis, Cha | 23-28 |
| 32, 33 | combat +0x1F, +0x20; mini +0x16 (33) | unknown (combat +31..32 "constant 4") | |
| 34 | combat +0x21, mini +5 | name (16 bytes) | 19 |
| 35 / 36 | charrec +0 / +4 | XP / next XP | |
| 37-39 | charrec +8, +0xA, +0xC | base HP, high HP, base PSP | |
| 40 | charrec +0x10 | legal-class bits (DS2 adds classes 9-12: 0x2000, 0x4000, 0x8000, 0x1) | 17 (other bits) |
| 41 / 42 / 43 | charrec +0x12 / +0x13 / +0x14 | race (DS2 codes) / sex (1 male, 2 female) / alignment | 20 / 21 / 22 |
| 44-49 | charrec +0x15..0x1A | Str..Cha | 29-34 |
| 50-52 / 53-55 | charrec +0x1B.. / +0x1E.. | class codes / levels | 35-40 |
| 56-71 | charrec +0x21..0x30 | base AC, move, MR, blows, attacks, damage | |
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
reads were untranslatable. Not mapped yet (the codes differ or are unchecked): status 22, allegiance 23, race 41,
class bits 40, SEARCH criteria (DS1's field 72 only).
