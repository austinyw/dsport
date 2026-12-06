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

## Disassembling DSUN.EXE
- `nasm` 3.02 is installed via `scoop install nasm` (shims `nasm` and `ndisasm` in `C:\Users\austi\scoop\shims`, on Windows PATH).
- Use `ref/opends/tools/ovr-map/ovr-map.py` with the venv's Windows `python.exe` to map and disassemble 16-bit Borland overlay segments:
  `.venv/Scripts/python.exe ref/opends/tools/ovr-map/ovr-map.py "<path-to-DSUN.EXE>" --syms ref/opends/tools/ovr-map/syms/<ds1|ds2>.toml --disasm <SEG> [--limit N]`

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
  - `NAME` (item names, 25-byte records), `IT1R` (item types, 115 × 20 bytes in DS1), `PORT` portraits (the only portrait store; chunk id = portrait id the dialog opcodes pass). DS1: 112 chunks, 32x32 RLE whose rows decode upside-down (flip vertically); DS2: 178 chunks, 72x72 PLNR (one 73x72). Built to D1P/D2Pnnn{L,M,S}.bmp + pictures.2da by tools/portraits.py.
  - `PAL ` (DS1 region palette = **PAL <region id>**, FF uses PAL 1), `WALL` (DS1 only). Region palettes differ from PAL 1 at 80-127 and 224-239 (region tint), a few regions also at 240-248 and odd low entries; regions 2-5 use PAL 1 unchanged. RESOURCE PAL 1000 (UI) differs from PAL 1 at the same 80-127/224-239. OBJEX sprites use those entries heavily (~10% of pixels at 96-111, ~1% at 240-252), so the port writes each placed sprite with its region's palette and PCs, spawned creatures and effects with PAL 1 (`Game.world_pal`); no object is placed in two regions with different palettes (sprite-palettes, 2026-12-03).
- **SEGOBJEX (DS1) / OBJEX (DS2)**:
  - `OJFF` 16 bytes: `xoff, yoff, z, ..., bmp_id@12, scmd_id@14`.
  - `RDFF` records: entry types 1 = object/item, 2 = combat, 4 = character.
  - `SCMD` animation scripts, `BMP `/`CBMP` images.
- **RESOURCE**:
  - UI: `WIND`, `BUTN`, `EBOX`, `APFM`, `ICON`, `BMP `.
  - Text and sound: `FONT`, `TEXT`, `SPIN` (spell text), `BVOC` (= Creative VOC).
  - `FONT` 100 is the only font (DS1 = DS2, 8299 bytes): 264-byte header (+2 glyph height 9, +8..263 identity byte map), 256 u16 glyph offsets at 264, each glyph u16 width + width x 9 bytes. Pixels: 0 clear, 254 ink (recoloured by the engine: white/yellow/orange text), 20 shadow (PAL 1000: 56,56,84). Codes 128+ are CP437 accents; game text is 7-bit. Converted by `tools/fonts.py` to a GemRB BAM font (cycle k = char k+1; cycles 0/1 heights = baseline/line height; GemRB has no tab handling, so tab needs its own blank glyph; BAM fonts can't scale, so glyphs are pre-scaled 2x: ~12 px a letter, wider than the demo's Lato 14, so short button labels).
  - Music: `GSEQ`/`LSEQ`/`PSEQ` (XMI), `PAL ` 1000.
- **CINE (DS1)**: `BMA `/`ACF ` cinematics. DS2 uses external `.FLI` files.
- **Saves**: `CHARSAVE` = `CHAR`, `PSIN`, `PSST`, `SPST`, `CACT`, `PREF`. `DARKRUN` = `SAVE`, `RGxx`.
- DS2 `CHAR` (ds2-new-game-party, 2026-12-03): an RDFF whose type-2 entry is the 58-byte combat block (name at +42) and whose type-3 entry is the 66-byte character record: +0 i32 XP, +4 i32 XP value, +8 u16 HP, +12 u16 PSP, +18 race (`ds1_parsers._RACE_NAMES`), +19 sex (1 M, 2 F), +20 alignment (1-9: LG LN LE NG TN NE CG CN CE, as `actors.ds_alignment`; checked against the DS2 captures' default party and the druids' 5 = TN, ds2-roster-party-portraits), +21..26 STR DEX CON INT WIS CHA, +27..29 classes (`_CLASS_NAMES`, elemental cleric/druid/ranger), +30..32 levels. `PSIN` = 1 byte, the discipline bitmask (1 psychokinesis, 2 psychometabolism, 4 telepathy; 7 = psionicist); `PSST` = 34 bytes, one per power in SPIN order (DS1 139-172, DS2 236-269; `pregens.PSI_LIST`), nonzero = known (DS2 2, sometimes 3/4/6 on NPCs; DS1 8). Evidence (ds2-roster-fidelity, 2026-12-03): in the DS1 and d1save saves a one-discipline character knows four powers of that discipline plus Mind Blank (psychokinesis Detonate, Ballistic Attack, Control Body, Inertial Barrier; psychometabolism Life Draining, Biofeedback, Flesh Armor, Graft Weapon; telepathy Superior Invisibility, Ego Whip, Intellect Fortress, Psionic Blast), and DS2's psychokinesis and telepathy sets fit too. DS2's psychometabolism set is the odd one: Detonate, Life Draining, Adrenalin Control, Biofeedback, Lend Health (no Mind Blank); a DS2 psionicist (PSIN 7) knows 18. Every roster member with the same PSIN has the same PSST. `SPST` = 15 bytes, a bitmask set only on the preservers (Meggyn, Ar'Anda): the wizard spellbook, bit n LSB first = DS2 SPIN n + 1 (ds2-roster-spells-records, 2026-12-04: Meggyn `09 29 41 28` = Armor, Chill Touch, Magic Missile, Wall of Fog, Detect Invisibility, Glitterdust, Stinking Cloud, Fireball, Haste, four 1st-, three 2nd- and two 3rd-level spells; MSB first would give Color Spray, Grease, ... Hold Undead). LSB first is confirmed by a played save (ds2-spst-bit-order-check, 2026-12-05: the install's `cloud_saves\CHARSAVE.GFF`): its debug character "Test" (CHAR 35, level 15) has SPST `ff x14 07`, 115 bits, which LSB first reads as exactly SPIN 1-115, every DS2 wizard spell (116 starts the priest list); MSB first would drop the three 10th-level spells and add the priest spells 118-120. That save's six other preserver books (Oronis, Ar'Anda, Aravinda, Zertus, Terranus; 9, 14 or 18 spells) all come out level-sorted LSB first, e.g. 4/3/2 for every 9-spell book, while MSB first gives 3/4/2 or 2/4/3 for three of them. Some NPC SPST chunks are 9 bytes (72 bits), not 15. Record +0x31..0x35 = the five saves (DEATH WANDS POLY BREATH SPELL, stored without the racial bonus the port's tables add: Borzak the mul 11 12 11 13 13), combat block +0x16 = THAC0; the record holds no thief skills or proficiencies. The combat block's first u16 = record +8 = HP; combat +2 = record +12 = PSP; no portrait id in either (task ds2-roster-dosbox-check). `tools/pregens.py --ds2-roster <CHARSAVE.GFF>` prints each member's xp, hp, PSIN and powers. The install's shipped `CHARSAVE.GFF` holds the joinable NPCs (ids 29-33, 50-53) and a ten-character level 6-7 roster (ids 34-43: Frin'kal'kan, Bzz'klkd'ng, Clk'whrr, Meggyn, Zontorra, Borzak, Ar'Anda, Terrannus, Thy'rokh, Gerakis), the port's DS2 pregens (`gemrb/pregens/parties_ds2.txt`). A DS2-created character (a save's CHAR ids 27-34, names from RESOURCE.GFF `TEXT` 0-32 male / 100-118 female / 200-207 thri-kreen random names) starts at level 7 single-class, 6 per class multi-class.

## Items (DS1)
- Item instance = an RDFF's first entry (type 1, 21 bytes): id (negated OJFF id), quantity, value (ceramic; 9999/65000 = priceless/quest), item_index (IT1R row), charges, special class (4 mundane, 5 container/wand, 6 magic), slot (0xFF unequipped), name_idx (NAME), bonus. `extract/ds1/records/item_records.json` (755 records, also scenery such as doors and chests).
- IT1R row (20 bytes): +0 equip-class bits (1 melee, 2 missile, 4 shield, 8 ammo, 0x10 thrown), +2 damage-type bits (8 blunt, 0x10 slash, 0x20 pierce), +4 u16 weight in tenths of a pound, +8 material, +9 placement (1 chest, 2 waist, 3 arms, 4 feet, 5 hand, 6 head, 7 neck, 8 cloak, 9 finger, 10 legs, 11 ammo, 12 missile weapon), +10 range, +11 attacks (half-rounds), +12 sides, +13 dice, +14 to-hit/damage bonus, +15 flags (2 missile, 0x40 two-handed, 0x80 armor), +16 legal-class mask, +18 base AC. (The vendored parser reads weight as one byte: parse IT1R directly.)
- DS2 has no IT1R: its base types are OBJEX.GFF `'ALL '` id 4 (102 x 15 bytes: +0 equip, +1 damage bits, +2 weight u8 (mostly 0), +3 breakage threshold, +4 material, +5 placement, +6 range, +7 attacks, +8 sides, +9 dice, +10 bonus, +11 flags, +12 u16 legal class, +14 base AC); a DS2 item record is 23 bytes (+10 base-type row, +14 u16 charges, +18 special, +19 slot, +20 name = 1-based line of RESOURCE.GFF TEXT 1000, +22 = the enchantment: 1-4 only on special classes 5/6, and the DS2 captures show the default party's +1 Longsword, +1 Gythka, +1 Chatchka, +4 Dragonsbane where those records hold 1, 1, 1, 4; `items.load_records` takes it as `bonus`, task ds2-default-party-start-state). A CHARSAVE.GFF `CHAR` RDFF carries the character's items as further type-1 entries in the same 23-byte layout, id = minus the matching OBJEX RDFF (the default party's 15 all have one), +19 slot (DS2: 9 chest, 6 legs, 0 arms, 3 and 10 hands, 2 missile weapon). See `items.DS2BaseType`, `ds1_parsers.parse_ds2_item_records`.
- Item picture: the base object's OJFF `bmp_id` world sprite (frame 0, mostly 8-16 px). Only 29 ICON ids coincide; those are UI buttons, not item art.
- GPL item ops: `GIVE(n, item, to, from)` (from 9999 = create; returns 0 when the inventory is full, scripts then CLONE the item at the PC's cell), `TAKE(n, item, from, to)` (32767 = all, 32766 = party, to 9999 = destroy), `SEARCH(32766, range=[77,80], field[72](4)=name(-id))` = party has item, `DROP(n, item, who)` drops to the ground (`DROP(32767,32767,who)` = everything). Counts in DS1 GPL: GIVE 186, TAKE 92, SEARCH 173, DROP 26, USEWITH registrations 82, PICKUP 8.

## Doors (DS1, `tools/doors.py`)
Source: DSUN.EXE reference, Doors (`ref/yuan-ti/.github/instructions/dsun-exe-reference.md`). `tools/doors.py --list [region]` prints them.
- A door is an ETAB object with OJFF number 0x46A-0x49C or 0x803-0x898: 166 placed, in regions 1C 1D 1E 26 27 28 29 2A 2C. The other leaf of a double door is the number one up (odd) or one down (even).
- RDFF item record: +0x0F (`flags` in item_records.json) = state: 1 closed, 2 locked (implies closed), 4 stuck, 8 secret. +0x0E (`charges`) = size: 0-9 extra cells east, 10+ = n-10 extra cells south. Cells start at the ETAB position ÷ 16.
- Closed blocks all its cells (GMAP 0xC0, set when the region loads); open frees them except the hinge = the first cell, if the cell before it (west, or north) is free or the door is longer than one cell. The map files block only hinges, so a closed door is walkable in the raw GMAP.
- Frames: SCMD slot 1 = closed, 2 = opening, 3 = closing; the last frame of a sequence is its resting frame, with the hot spot from that record (OJFF anchor without SCMD).
- Toggle doors (all slots start at the same record, header byte 0x44 set): only the arena pen gate 2059 (SCMD 160). It rests in slot 0 (frame 1, open) and REQUEST 5 plays the 0x44 sequence (frame 0, the portcullis down). MAS 42 toggles it closed and BLOCK_CELLs (30,21),(31,21) on entry; its scripts never call SET_DOOR, and its cells (31,21),(32,21) get no hinge.
- The arena side gates 2057/2053 are stuck closed on blocked map edges; no script opens them.
- DS2 (ds2-actor-mind-doors, 2026-12-03): the same door test function (DS2 DSUN.EXE file 0x6944E) checks one range, 0x960-0xB85 (2400-2949); OBJEX has 44 door objects (2400-2770, named "Door"), 54 placed. The 23-byte DS2 item record keeps the size at +0x0E (`charges`) and the state at +0x10 (`mirror` in item_records.json; file 0x691EA reads [bx+0x10] where DS1's matching code at 0x6290D reads [bx+0x0F]), same bits (0x69700 refuses an unforced open while state & 0x0C). 31 of 52 DS2 door records are 5 (closed, stuck). DS2 doors have no SCMD: the BMP holds 2-3 frames, taken as closed = first, open = last, both at the OJFF anchor (the hinge); checked in game (ds2-door-frames, scenario ds2_door, 2026-12-03): a door in a N-S wall is an edge-on pole closed and a face-on panel swung into the room open, a double door in an E-W wall is two leaves meeting closed and two leaves against the jambs open. `doors.is_door(game, oid)` and `doors.records(game)` pick the game.
- DS2 sprites (ds2-party-figures, 2026-12-03): OJFF +14 (DS1's SCMD id) is 0 in all 4479 DS2 records; DS2's SCMD (538) and CBMP (130) chunks are numbered like the BMP they animate, same SCMD format (missing slots 0xFFFF; records add flag 0x40, hot spot). CBMP n is BMP n's combat sheet (flag-0x20 frames), where DS1 uses BMP n + 1. DS2's party figures are OJFF 300-313 like DS1's, same race/sex order, but half-elves have their own BMPs and the frames are in another order (11-15 frames; e.g. SCMD 25: stand S 0 N 1 E 2, walk S 4 0 5 0, N 6 1 7 1, E 8 9 2 10 11). `sprites.creature_bam` takes stand and walk from the SCMD's action 0/1 slots.
- DS2 creatures (ds2-creature-animation, 2026-12-03): of the 486 BMPs with an SCMD, 131 have a walk (action 1) slot in all four facings: the creatures (`sprites.creature_scmd`; most have a CBMP, 11-21 frames, two have 1 frame). The rest have walk slots in 0, 1 or 2 facings: spell effects and props (the 8000-8211 objects, 2-20 frames). DS2 walk records nearly all carry flag 0x40 with a hot spot (hx, hy), e.g. SCMD 25 E walk hx 6 9 0 0 6, hy 30, on frames 15-23 px wide; the W (mirrored) slots have other hx values (0 3 0 0 2), so hx is not simply a mirrored anchor. **Meaning** (ds2-scmd-hot-spots, 2026-12-04): DS2 DSUN.EXE file 0x28D4E is DS1's `object_apply_scmd_record` test (`1DF3:1D8A`): for a creature (type-table byte 2) without flag 0x40 the hot spot is (width / 2, height), else the record's (hx, hy) (hx byte, hy sign-extended); DS2 also skips flag-less objects 0x2AF9/0x2AFA. The draw (`217D:0070`) puts the frame's top-left at world position minus the hot spot with no mirror term, so hx counts from the left edge of the frame as drawn (mirrored or not). hy keeps the head level: SCMD 25 N walk frames 6/7 are 36 px tall (the rear foot reaches below the body), hy 28, frame 1 32 px, hy 30, so the top stays at -28/-30 where the bottom anchor gives -36/-32. hx does not steady the figure: over the 524 walk cycles of the 131 creature SCMDs the head's x spread is 4.2 px with hx and 3.4 px with the centre, its y spread 1.5 px with hy and 3.0 px with the bottom (2452 of 2470 walk records carry 0x40), and the E/W stand frame 2 has hx 0 (figure 6 px right of its position). DS2 walks also step the world position by the records' dx/dy (E: 4 3 1 4 3 1 = 16 px), which GemRB replaces with smooth motion. So `creature_bam(..., hot_y=True)` (DS2 only) anchors flag-0x40 frames at (width / 2, hy); DS1's BAMs are unchanged.

## DS2 creature AI (ds2-actor-mind-doors)
DS2 has no DS1 mind byte (combat +0x1E, field 75). Its script field map, OBJEX FNFO 1 (5 groups of 98 words like DS1's GPLX 1; FNFO 2 the types), gives the combat block's bytes fields 0-34 ([DS2 field map](/reference/ds2-field-map.md)) and none is a disposition: +16 is the PC template number (1-13 on the 18 party/joinable rows, else 0), +23 the priority (field 9). No DS2 script writes an AI field (REQUEST 18 sets allegiance only). So `parse_ds2_monsters` writes mind 2 (DSCOMBAT) for every creature, and who fights is the allegiance's EA ([ds2-allegiance-ea](/tasks/ds2-allegiance-ea.md)).

## Images (`dsimg.py`)
Chunk layout: u16 frame count at +4, u32 frame offsets at +6. Each frame is `u16 w, u16 h, byte, tag`, where the tag is `PLNR`, `PLAN` or (otherwise) DS1 RLE. RLE rows are stored bottom-up. Palettes are 6-bit VGA ×4. Index 0 is transparent.

## Sprites / SCMD (`scmd.py`, `sprites.py`)
SCMD header: 32 u16 start indexes, slot = facing(N,E,S,W)×8 + action. Records are 8 bytes: frame, delay (96 Hz), flags (1 jump, 2 stop, 4 mirror, 0x20 combat sheet, 0x40 creature hot spot from hx, hy instead of width / 2, height), dx, dy, hx, hy (signed; the frame is drawn at world position minus (hx, hy), measured on the frame as drawn), sound.

Standard creature = SCMD 2, 15 frames: 0 S stand, 1 N stand, 2 E stand, 3-6 S walk, 7-10 N walk, 11-14 E walk. West = mirrored East. Creature sprites are about 20-50 px tall, so the port uses a 3x scale.

## GPL (see `gplir.py`, [GPL semantics](/translation/gpl-semantics.md))
- Words are big-endian. Expressions evaluate left to right with no precedence. Strings use a 7-bit packed codec.
- Variables: globals gflag (808), gnum (200), gbignum (20), gstr (10); per-chunk locals lflag, lnum, lbignum, lstr; gname = engine registers.
- `IF T`: jump to T when accum is 0. `ELSE T`: jump only if the IF branch ran. `WHILE` = IF, `WEND` = JUMP.
- `COMPARE` / `IFCOMPARE v,T` / `ORELSE T` / `CMPEND`.
- `RAND n` returns 0..n inclusive.
- Trigger registrations in MAS: `CREATE_TALKTO_TRIGGER(handler_off, gpl_chunk, name(-obj))` and similarly attack/look/use/usewith/noorders. Move tile/box triggers take `(x, y[, w, h], off, chunk, flag)`.
