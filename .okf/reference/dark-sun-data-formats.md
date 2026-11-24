---
type: reference
title: "Dark Sun data formats"
description: "Working notes on the DS1/DS2 GFF container, chunk types, images, SCMD sprites and GPL, verified with tools/gff.py."
status: draft
tags: [formats, gff, gpl, sprites, reference]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: formats-md
    resource: git:77ea09f:docs/FORMATS.md
    title: "docs/FORMATS.md (removed; content moved here)"
---

# Dark Sun data formats

Verified against our files with `tools/gff.py`. Deeper specs: `ref/opends/docs/reference/*.md` (file-, region-, object-, presentation-formats, gpl-vm, gpl-bytecode, dialogs, asset-bindings) and `ref/yuan-ti/.github/instructions/dsun-exe-reference.md`. Container reader details: [GFF container format](/conversion/gff-container-format.md).

## GFF container ("GFFI"), little-endian
- Header: `'GFFI'`, u32 version (0x00030000), u32 dataLoc (0x1c), u32 tocLoc, u32 tocLen, u32 flags.
- TOC at tocLoc: u32 typesOffset, u32 freeListOffset, u16 numTypes, then the types.
- Each type: `char[4] tag`, `u32 count`.
  - plain: count × `{u32 id, u32 loc, u32 len}`
  - count bit31 set (segmented): `u32 total, u32 gffiIdx, u32 nseg`, nseg × `{u32 firstId, u32 n}`. The offsets are in the `GFFI` chunk #gffiIdx: `u32 n`, then n × `{u32 loc, u32 len}`.

## Chunk types seen
- **RGN files** (DS1 `RGNxx`, 33 including the FF test map; DS2 `RGN0xx`, 20):
  - `TILE`: 16x16 tile images.
  - `RMAP` (DS1) / `MAP ` (DS2): 128x98 grid of tile ids.
  - `GMAP`: same grid. Bits 0-4 = DS1 wall index into GPLDATA `WALL[rid*100+w-1]`, 0x40 = blocked, 0x80 = blocks line of sight.
  - `ETAB`: 8-byte placements `{s16 x, s16 y, s8 z, u8 flags (bit7 mirror), s16 objid}`. DS1 object ids are negative.
  - `PAL ` (DS2 only), `RNME` (DS2 region name).
- **GPLDATA**:
  - `GPL ` scripts (217 in DS1, 330 in DS2) and `MAS ` region masters (MAS id = region id; MAS 99 = global).
  - `GPLI`/`GPLX` indices (GPLX 1 [0x3DE:+0x63] = SEARCH field types).
  - `NAME` (item names, 25-byte records), `IT1R` (item types, 115 × 20 bytes in DS1), `PORT` portraits.
  - `PAL ` (DS1 region palette = **PAL <region id>**, FF uses PAL 1), `WALL` (DS1 only).
- **SEGOBJEX (DS1) / OBJEX (DS2)**:
  - `OJFF` 16 bytes: `xoff, yoff, z, ..., bmp_id@12, scmd_id@14`.
  - `RDFF` records: entry types 1 = object/item, 2 = combat, 4 = character.
  - `SCMD` animation scripts, `BMP `/`CBMP` images.
- **RESOURCE**:
  - UI: `WIND`, `BUTN`, `EBOX`, `APFM`, `ICON`, `BMP `.
  - Text and sound: `FONT`, `TEXT`, `SPIN` (spell text), `BVOC` (= Creative VOC).
  - Music: `GSEQ`/`LSEQ`/`PSEQ` (XMI), `PAL ` 1000.
- **CINE (DS1)**: `BMA `/`ACF ` cinematics. DS2 uses external `.FLI` files.
- **Saves**: `CHARSAVE` = `CHAR`, `PSIN`, `PSST`, `SPST`, `CACT`, `PREF`. `DARKRUN` = `SAVE`, `RGxx`.

## Items (DS1)
- Item instance = an RDFF's first entry (type 1, 21 bytes): id (negated OJFF id), quantity, value (ceramic; 9999/65000 = priceless/quest), item_index (IT1R row), charges, special class (4 mundane, 5 container/wand, 6 magic), slot (0xFF unequipped), name_idx (NAME), bonus. `extract/ds1/records/item_records.json` (755 records, also scenery such as doors and chests).
- IT1R row (20 bytes): +0 equip-class bits (1 melee, 2 missile, 4 shield, 8 ammo, 0x10 thrown), +2 damage-type bits (8 blunt, 0x10 slash, 0x20 pierce), +4 u16 weight in tenths of a pound, +8 material, +9 placement (1 chest, 2 waist, 3 arms, 4 feet, 5 hand, 6 head, 7 neck, 8 cloak, 9 finger, 10 legs, 11 ammo, 12 missile weapon), +10 range, +11 attacks (half-rounds), +12 sides, +13 dice, +14 to-hit/damage bonus, +15 flags (2 missile, 0x40 two-handed, 0x80 armor), +16 legal-class mask, +18 base AC. (The vendored parser reads weight as one byte: parse IT1R directly.)
- Item picture: the base object's OJFF `bmp_id` world sprite (frame 0, mostly 8-16 px). Only 29 ICON ids coincide; those are UI buttons, not item art.
- GPL item ops: `GIVE(n, item, to, from)` (from 9999 = create; returns 0 when the inventory is full, scripts then CLONE the item at the PC's cell), `TAKE(n, item, from, to)` (32767 = all, 32766 = party, to 9999 = destroy), `SEARCH(32766, range=[77,80], field[72](4)=name(-id))` = party has item, `DROP(n, item, who)` drops to the ground (`DROP(32767,32767,who)` = everything). Counts in DS1 GPL: GIVE 186, TAKE 92, SEARCH 173, DROP 26, USEWITH registrations 82, PICKUP 8.

## Images (`dsimg.py`)
Chunk layout: u16 frame count at +4, u32 frame offsets at +6. Each frame is `u16 w, u16 h, byte, tag`, where the tag is `PLNR`, `PLAN` or (otherwise) DS1 RLE. RLE rows are stored bottom-up. Palettes are 6-bit VGA ×4. Index 0 is transparent.

## Sprites / SCMD (`scmd.py`, `sprites.py`)
SCMD header: 32 u16 start indexes, slot = facing(N,E,S,W)×8 + action. Records are 8 bytes: frame, delay (96 Hz), flags (1 jump, 2 stop, 4 mirror), dx, dy, hx, hy, sound.

Standard creature = SCMD 2, 15 frames: 0 S stand, 1 N stand, 2 E stand, 3-6 S walk, 7-10 N walk, 11-14 E walk. West = mirrored East. Creature sprites are about 20-50 px tall, so the port uses a 3x scale.

## GPL (see `gplir.py`, [GPL semantics](/translation/gpl-semantics.md))
- Words are big-endian. Expressions evaluate left to right with no precedence. Strings use a 7-bit packed codec.
- Variables: globals gflag (808), gnum (200), gbignum (20), gstr (10); per-chunk locals lflag, lnum, lbignum, lstr; gname = engine registers.
- `IF T`: jump to T when accum is 0. `ELSE T`: jump only if the IF branch ran. `WHILE` = IF, `WEND` = JUMP.
- `COMPARE` / `IFCOMPARE v,T` / `ORELSE T` / `CMPEND`.
- `RAND n` returns 0..n inclusive.
- Trigger registrations in MAS: `CREATE_TALKTO_TRIGGER(handler_off, gpl_chunk, name(-obj))` and similarly attack/look/use/usewith/noorders. Move tile/box triggers take `(x, y[, w, h], off, chunk, flag)`.
