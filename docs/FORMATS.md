# Dark Sun data formats: working notes

These notes are verified against our files with `tools/gff.py`. Deeper specs are in `ref/opends/docs/reference/*.md` (file-, region-, object-, presentation-formats, gpl-vm, gpl-bytecode, dialogs) and `ref/yuan-ti/.github/instructions/dsun-exe-reference.md`.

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
  - `NAME` (item names), `IT1R` (item types), `PORT` portraits.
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

## Images (`dsimg.py`)
Chunk layout: u16 frame count at +4, u32 frame offsets at +6. Each frame is `u16 w, u16 h, byte, tag`, where the tag is `PLNR`, `PLAN` or (otherwise) DS1 RLE. RLE rows are stored bottom-up. Palettes are 6-bit VGA ×4. Index 0 is transparent.

## Sprites / SCMD (`scmd.py`, `sprites.py`)
SCMD header: 32 u16 start indexes, slot = facing(N,E,S,W)×8 + action. Records are 8 bytes: frame, delay (96 Hz), flags (1 jump, 2 stop, 4 mirror), dx, dy, hx, hy, sound.

Standard creature = SCMD 2, 15 frames:
- 0 S stand, 1 N stand, 2 E stand
- 3-6 S walk, 7-10 N walk, 11-14 E walk
- West = mirrored East.

Creature sprites are about 20-50 px tall, so the port uses a 3x scale.

## GPL (see `gplir.py`, PLAN §11 lessons)
- Words are big-endian. Expressions evaluate left to right with no precedence. Strings use a 7-bit packed codec.
- Variables:
  - globals: gflag (808), gnum (200), gbignum (20), gstr (10)
  - per-chunk locals: lflag, lnum, lbignum, lstr
  - gname = engine registers
- `IF T`: jump to T when accum is 0. `ELSE T`: jump only if the IF branch ran. `WHILE` = IF, `WEND` = JUMP.
- `COMPARE` / `IFCOMPARE v,T` / `ORELSE T` / `CMPEND`.
- `RAND n` returns 0..n inclusive.
- Trigger registrations in MAS: `CREATE_TALKTO_TRIGGER(handler_off, gpl_chunk, name(-obj))` and similarly attack/look/use/usewith/noorders. Move tile/box triggers take `(x, y[, w, h], off, chunk, flag)`.
