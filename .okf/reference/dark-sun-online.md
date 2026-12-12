---
type: reference
title: "Dark Sun Online: reference data (never ported)"
description: "How Dark Sun Online's data is laid out locally and how to search it, plus a catalogue of its regions; DSO is a reference only, mined for ideas, and none of its text or data is committed or shipped."
status: draft
tags: [dso, reference, gpl]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
sources:
  - id: gpldata
    resource: "D:/Downloads/gemrb/DSO (GPLDATA.GFF, via extract/dso/game)"
    title: "All 298 GPL and 69 MAS chunks, disassembled by tools/gpl.py, indexed by tools/dso_text.py on 2026-12-10"
---

# Dark Sun Online

Dark Sun Online: Crimson Sands (1997 MMO, same GFF engine as DS1/DS2) lives in `D:\Downloads\gemrb\DSO`. It is a
reference only: never ported, nothing shipped, and its text is third-party, so everything derived from it stays under
the gitignored `extract/dso/`. Only methods and counts go into this page.

`extract/dso/game/` is a hard-linked view of its GFFs with `RESFLOP.GFF` linked as `RESOURCE.GFF`, so the DS1/DS2
tools run on it unchanged.

## Regions

A design reference for DSO's 90 regions (task dso-region-catalogue, 2026-12-10). Renders and thumbnails stay in
`extract/dso/maps/` and `extract/dso/sheets/maps.png`; no DSO image is committed.

**Rebuild** (main checkout, after the GPL step under "GPL text"):

```
.venv/Scripts/python.exe tools/region.py extract/dso/game all --objects -o extract/dso/maps
.venv/Scripts/python.exe extract/dso/catalogue/catalogue.py > extract/dso/catalogue/regions.txt
```

`catalogue.py` (gitignored with the rest of `extract/`) prints per region: extent, placements, named objects, the
scripts its MAS reaches, and for regions named like a DS2 one the comparison below.

**Method:**
- Region ids are hex (`RGN049.GFF` = 0x49); MAS scripts are numbered by the same id in decimal (Altaruk 0x49 =
  `mas073`). Every region is the usual 128x98 cell grid (MAP 12544 bytes, inline PAL, its own TILE set).
- *Used cells*: cells whose tile differs from the region's most common tile (the blank fill), with their bounding
  box. Full-grid outdoor maps read `0-127 x 0-97`.
- *Placements*: ETAB entries; *creatures*: those whose object id has a monster RDFF (`records/monsters.json`).
- *Named objects*: placed ids with a monster or item RDFF name. DSO gives most scenery its own id range per region
  (Altaruk 15600-15760, Pyramid 10878-11000, Shadow Square 1 17285-17355...) with no name record, so the named
  objects are mostly creatures, containers and props. The DS2-shared regions keep DS2's layout but renumber every
  object (Pyramid and Yuan-ti Tunnels by a constant +1211 / +1217), so DS2 and DSO object ids never compare.
- *Scripts*: GPL scripts reached from the region's MAS through trigger set-ups and `CALL_GLOBAL`, as `dso_text.py`
  does, with its `shared` library scripts (reached from more than 6 regions) left out; *msgs*: messages in those
  scripts. 36 of the 60 real regions reach no own script (Balic, the guild halls, the Shadow Square and Rich Tyr
  houses, Pyramid, Cosmos, Cloud, Mines, Catacombs, Temple...), so those were either driven by the shared libraries and the server or never wired.

**Filler** (not listed): 17 blank colour-sand fields 0x1A-0x29 and 0x58 (one marker placement each, 20-48 on five
White/Ash/Grey Sand variants); 11 salt-flat arenas 0x4D-0x4E, 0x52, 0x5C-0x63 (a sand field with one painted
figure each: bullseye, hand, crescents, circles, arrowhead, fort, maze; 1-38 placements, no scripts); the
object/tile palettes Limbo 2 / Limbo 1 (0xFE/0xFF: 280 and 818 placements laid out in rows, including 151 creature
samples).

**Real regions** (cells: used cells and their box; place: placements, creatures in brackets):

| id | name | cells | place | named objects | scripts (msgs) | what the render shows |
|---|---|---|---|---|---|---|
| 0x01 | forest | 10935, full | 711 (2) | Plant 25 | 261 (22) | DS2's forest, almost unchanged (see below) |
| 0x0F-0x14 | Guild Hall 1-6 | 188-1283, x0-48 y0-47 | 180-279 (0) | Bookcase, Tapestry, Font, Campfire | none | six one-room guild interiors in the top-left corner of a coloured fill, each with its own furniture set |
| 0x19 | Balic | 9901, full | 168 (0) | none | none | a few walled buildings in the west strip and an empty street grid of plots over the rest |
| 0x31 | Dwarven Silt | 9691, full | 492 (0) | Tree 7 | 119 (117) | a dwarf village: a cluster of huts on a brown plateau ringed by silt |
| 0x32 | Tyr | 10057, full | 841 (0) | Wall 218 | 119 (117) | DS2's Tyr with a reworked south-west quarter and east edge (see below) |
| 0x33 | VA Headquarters | 5030, x0-61 y0-81 | 373 (2) | none | 295-297 (176) | a new single-building maze of rooms on the left half (see below) |
| 0x34 | Pyramid | 8351, full | 834 (10) | Plant 36 | none | DS2's Pyramid, nearly unchanged (see below) |
| 0x35 | Lava1 | 11685, full | 3 (0) | none | none | dark rock islands in a lava sea; no content placed |
| 0x37 | El's Temple | 10540, full | 263 (0) | none | none | a walled forest compound with the temple in the north (see below) |
| 0x38 | Mines | 7141, x0-127 y0-96 | 397 (0) | none | none | a grid of rock-cut mine galleries |
| 0x39 | Pirate Cove | 9104, full | 491 (14) | none | 220-234, 266 (589) | a cave network with a cove opening on the north-east |
| 0x3A | Underdark | 6837, x0-126 y1-97 | 966 (4) | Mine car 30, Rudder 25, Bones 18, Door 18, Orb 14 | 209-219 (230) | blue-stone dungeon of corridors and rooms, mine-cart tracks |
| 0x3B | Elven Caravan | 10151, full | 213 (17) | Rune Staff 2, Hakkimo, Cobaaku, Tobuu, Dukkaru (named elves) | 98-109 (858) | two side-by-side desert sub-maps, each an oasis camp of tents beside a trail |
| 0x3D | Clockwork Minis | 5404, full | 995 (0) | Mining machine 24 | 286-293 (46) | a grid of small grey-stone mechanical rooms (sub-maps) |
| 0x40 | Lava2 | 11691, full | 32 (0) | none | none | Lava1's twin: rock islands in lava, markers only |
| 0x41 | Island Minis | 11123, full | 999 (12) | none | 193-206 (523) | several small islands (sub-maps) with green groves on a pink sea |
| 0x43 | Below Tyr | 5713, x2-124 y4-96 | 628 (0) | Niche 34 | 240 (43) | a sewer/crypt maze of green-stone corridors with burial niches |
| 0x46 | Caravan Way | 6633, full | 1099 (22) | none | 35: 9-11, 40-70 (3467) | a market street of shops and stalls, the most scripted region |
| 0x47 | Shadow Square | 9922, full | 934 (11) | none | 20: 9-11, 40, 172-174, 239-253 (1934) | a town square of houses and courtyards; its 8 house interiors are 0x64-0x6B |
| 0x48 | Arena | 5409, full | 523 (8) | none | 38, 99, 252 (170) | an arena building with tiered rooms in the top half; the bottom half is empty |
| 0x49 | Altaruk | 10239, x0-127 y0-79 | 668 (21) | none | 27: 3-36, 99, 239 (2443) | a walled trading town on a shore, a pier running south |
| 0x4A | Fields | 10990, full | 216 (5) | Bookcase 3 | 99, 111-115 (479) | orange farm fields in rows around a central farmhouse |
| 0x4B | Murder Mystery Ship | 8574, full (sea fill) | 100 (6) | Coal ember 2 | none | one ship deck in the middle of an empty sea |
| 0x4C | Great Spyre | 10852, full | 51 (3) | Seal, Loweman | 181, 183 (141) | pink badlands with spiral rock formations, sparse placements |
| 0x4F | Defiler vs Defiler | 10917, full | 153 (4) | Rock 3 | 90-96 (269) | a pink plateau with dark ash-pits, a duel ground |
| 0x50 | Clockwork Isle | 6174, x0-62 y0-97 | 217 (1) | none | 76-81 (284) | rock islets with clockwork buildings, left half only |
| 0x51 | Three Sands | 11052, full | 276 (6) | none | 99, 262-270 (385) | three sand colours (pink, orange, white) meeting, the white one a winding path |
| 0x53 | Catacombs | 5657, x2-123 y4-97 | 500 (0) | Niche 24 | none | a green-stone maze like Below Tyr |
| 0x54 | Blasted Land | 9154, full | 335 (0) | none | none | scorched brown waste crossed by cracks, one-off scatter objects |
| 0x55 | Storm Ship | 8571, full (sea fill) | 104 (1) | Shutters 6, Rope 3, Spellbook 2, Coal ember 2 | 256, 258 (71) | Murder Mystery Ship's deck reused |
| 0x56 | Merchant/Pirate Ship | 6482, full (sea fill) | 213 (14) | Pirate 12 | 256 (13) | two ships side by side, a boarding fight |
| 0x57 | Anti-clock | 6174, x0-62 y0-97 | 188 (1) | none | 82-88 (258) | Clockwork Isle's layout in grey (same used cells, own placements) |
| 0x59 | Temple | 4104, full | 587 (0) | none | none | a large sandstone temple of halls and side chambers |
| 0x5A | Org.Underground | 5871, x2-124 y2-95 | 755 (0) | none | none | a dense grey-stone maze |
| 0x5B | Underbrown | 5976, x0-121 y7-97 | 345 (0) | none | none | a dark purple-stone dungeon of large rooms |
| 0x64-0x6B | Shadow Square 1-8 | 160-3051, up to x0-127 y0-60 | 66-277 (0-1) | Rock, Door | none | Shadow Square's house interiors, one to three small rooms each in the top-left |
| 0x6E-0x72 | Rich Tyr 3-7 | 241-1961 | 59-310 (0-6) | Thug 4, Chest 12, Bell 6, Bookcase 4, Portal 3, Crack 4 | none | wealthy Tyr house interiors: one cross-shaped villa (3), six copies of one room spread over the map (4), a row of linked rooms (5), single rooms (6, 7) |

Also DS2 regions DSO keeps with new placements only: Yuan-ti Tunnels 0x36 (88 cells changed in x18-60 y58-84),
Volcano Level 1 0x3E (220) and 3 0x3F (406, 211 placements against DS2's 393), Mosaic 0x3C (238, 112 msgs) and
Cloud 0x42 (identical tiles; 92 of 130 / 630 of 656 placements at the same spots as DS2).

**Notable scenery** (task dso-scenery-object-names, 2026-12-11; rebuild with
`.venv/Scripts/python.exe extract/dso/catalogue/scenery.py > extract/dso/catalogue/scenery.txt`, gitignored). Each
placed non-creature object is named by its DSO RDFF if it has one, else by its sprite: the OJFF `bmp_id` frame 0
(size and palette-index pixels) is matched exactly against every DS1 and DS2 OJFF sprite, taking the name of a DS1/DS2
object with that sprite and an RDFF name. *Doors*: named `Door`, of DSO's door item type (IT1R row 38), or drawn
with the sprite of a DS1/DS2 door object named `Door` (`doors.py` id ranges, minus DS2 2770 `Hole`: its sprite, BMP
3647, is what 11330 and 14501 are, 5 placements in Pirate Cove and UnderTyr that earlier counted as doors).
*Containers*: Chest, Crate,
Barrel, Cabinet, Bookcase, Pot, Jar (the container names that occur). *Art*: all placements (creatures too) whose sprite is DS2 art / new DSO art.

Why most scenery stays unnamed: of 23338 non-creature placements, 1530 have a DSO RDFF and 371 more get a name from
a sprite match; the other 21437 are unnamed. 15226 placements reuse DS2 art, but DS2 itself names only objects with an
RDFF (items, doors, interactive props), and its walls, floors, furniture and rubble have none; 6219 use new DSO art
that matches nothing. No DSO sprite matches a DS1 sprite pixel for pixel, so all of DSO's reused object art comes
from DS2. So regions built from new art (the ships, Altaruk, Arena, Blasted Land, Three Sands, Rich
Tyr) show few names even when the render is full of props, and doors drawn in new art count as zero.

Why new-art doors can't be told apart (task dso-new-art-doors, 2026-12-12; `build/explore*.py` in that task's
worktree, not kept): DSO keeps DS2's door structure only for the doors it took from DS2. Its 49 IT1R-row-38 records
(2400-2505 plus 3146) are all named `Door` and keep the DS2 state at +0x10 (`mirror` 0/1/4/5), with 2-3 frame BMPs.
DSO's own doors and gates are generic scenery: IT1R row 47 (the row of fountains, beds and pools), state 0, and 1-3
frames (1345, 2217, 2266, 5136 and all 14 `Gate`s 3022-3043 have one frame: no open frame to draw). An unnamed
new-art placement has no RDFF at all, so only its sprite is left, and no frame rule fits: over all placed non-creature
objects, "2-3 frames, first frame at least 40 px high" matches 31 of 52 placements named Door/Gate, but also 80
placements of other named props (Snake, Shutters, Rope, ...) and 58 unnamed ones; adding "width changes by 8+
px between first and last frame" keeps 10 of the 52. Only 116 unnamed placements have 2-3 frames at all, so new-art
doors that open by frame are at most that many; telling which would take looking at their renders.

Looked at by eye (task dso-new-art-door-renders, 2026-12-12; contact sheet of every frame in that task's worktree
`build/doorsheet.png`, not kept): **none are doors**, so the doors column stays as is. Counted as placements with no
RDFF, not a creature, no sprite-match name and a 2-3 frame BMP, they are 93 placements of 42 BMPs (the 116 above
was counted another way). Of the 42, 9 are spell and effect sprites placed only in Limbo 1 (sparkles, vortices, a
skull burst). The rest are 2-3 pose figures (mostly Shadow Square and Caravan Way), tentacles, cobwebs, a tent, an
ice pool, a desk with a hinged front (BMP 631) and two tall wooden cabinets (BMP 3507/3508, 22 placements in Guild
Halls 1, 3, 4, 5). The cabinets are the nearest thing to a door, but they stand inside the rooms, not in a wall, and
their open frame shows a dark wooden inside, not the floor beyond. The two "torn canvas" pieces (BMP 4617/4618,
Storm Ship) are its sails. So any new-art door DSO has is drawn with a single frame (like the `Gate`s), and no
sprite rule finds it.

| id | name | doors | containers | named props (top 6) | art DS2 / new |
|---|---|---|---|---|---|
| 0x01 | forest | 1 | 3 | Plant 25, Campfire 4, Barrel 3, Bed 2, Trash 2, Ward 2 | 701 / 10 |
| 0x0F-0x14 | Guild Hall 1-6 | 0 | 13 | Bookcase 7, Campfire 6, Plant 4, Font 4, Crate 3, Bed 1 | 1162 / 176 |
| 0x19 | Balic | 0 | 3 | Rudder 2, Chest 2, Bell 2, Barrel 1, Bed 1 | 147 / 21 |
| 0x31 | Dwarven Silt | 0 | 2 | Tree 7, Crate 2, Campfire 1 | 280 / 212 |
| 0x32 | Tyr | 0 | 1 | Wall 218, Shutters 6, Barrel 1 | 836 / 5 |
| 0x33 | VA Headquarters | 0 | 3 | Bookcase 3, Bell 2, Book 1, Font 1, Garvinalia 1 | 361 / 12 |
| 0x34 | Pyramid | 1 | 3 | Plant 36, Draxan 12, Grate 11, Hole 5, Cabinet 2, Cork 2 | 828 / 6 |
| 0x35 | Lava1 | 0 | 0 | none | 1 / 2 |
| 0x36 | Yuan-ti Tunnels | 2 | 0 | Egg 10, Snake 9, Trash 5, Rock 4, Coins 4, Rocksap 2 | 397 / 19 |
| 0x37 | El's Temple | 0 | 0 | none | 263 / 0 |
| 0x38 | Mines | 0 | 0 | Ore vein 12, Ore 2, Crack 1 | 397 / 0 |
| 0x39 | Pirate Cove | 0 | 17 | Crate 12, Voucher 7, Coal ember 4, Barrel 4, Hole 3, Canvas 3 | 469 / 22 |
| 0x3A | Underdark | 18 | 9 | Mine car 30, Rudder 25, Bones 18, Orb 14, Flayer ichor 5, Crate 5 | 833 / 133 |
| 0x3B | Elven Caravan | 0 | 0 | Rune Staff 2, Guard 2, Campfire 1, Rock 1 | 144 / 69 |
| 0x3C | Mosaic | 0 | 2 | Tapestry 6, Table 5, Bust 4, Draxan 2, Body 1, Alchemy Device 1 | 124 / 6 |
| 0x3D | Clockwork Minis | 0 | 10 | Mining machine 24, Rune 19, Bones 16, Crate 8, Body 6, Statue 6 | 773 / 222 |
| 0x3E | Volcano Level 1 | 0 | 12 | Bookcase 7, Barrel 2, Crate 2, Table 1, Campfire 1, Book 1 | 701 / 10 |
| 0x3F | Volcano Level 3 | 0 | 0 | Bridge 14, Rune 5, Bones 2, Body 1 | 205 / 6 |
| 0x40 | Lava2 | 0 | 0 | Body 1 | 7 / 25 |
| 0x41 | Island Minis | 1 | 0 | Rune 6, Coal ember 6, Pool 4, Tree 4, Pyre 3, Rock 1 | 345 / 654 |
| 0x42 | Cloud | 0 | 0 | Dirt 12, Voucher 8, Rock 6, Pedestal 5, Switch 4, Stick 4 | 649 / 7 |
| 0x43 | Below Tyr | 0 | 0 | Niche 34, Bell 6, Bones 3, Trash 1 | 514 / 114 |
| 0x44 | Cosmos | 0 | 0 | Gate 12, Portal 4, Campfire 2, Bed 2 | 662 / 22 |
| 0x45 | UnderTyr | 2 | 1 | Bones 11, Trash 11, Body 4, Obsidian Golem 3, Sarcophagus 2, Hole 2 | 808 / 38 |
| 0x46 | Caravan Way | 4 | 8 | Rock 5, Cage 4, Plant 3, Crate 3, Bookcase 2, Barrel 2 | 766 / 333 |
| 0x47 | Shadow Square | 3 | 15 | Barrel 8, Crate 4, Fountain 3, Cabinet 2, Bell 2, Pedestal 2 | 639 / 295 |
| 0x48 | Arena | 0 | 0 | Statue 3, Rock 3 | 113 / 410 |
| 0x49 | Altaruk | 0 | 21 | Barrel 11, Crate 9, Rock 1, Bookcase 1, Book 1, Trash 1 | 192 / 476 |
| 0x4A | Fields | 0 | 11 | Bookcase 11, Campfire 1, Plant 1 | 39 / 177 |
| 0x4B | Murder Mystery Ship | 1 | 0 | Coal ember 2, Body 1 | 2 / 98 |
| 0x4C | Great Spyre | 0 | 0 | Seal 1, Writing 1 | 3 / 48 |
| 0x4F | Defiler vs Defiler | 0 | 0 | Rune 10, Rock 3, Note 1 | 22 / 131 |
| 0x50 | Clockwork Isle | 0 | 1 | Sarcophagus 2, Coal ember 2, Crate 1, Campfire 1, Rock 1, Bones 1 | 24 / 193 |
| 0x51 | Three Sands | 0 | 0 | Campfire 1, Drain 1 | 14 / 262 |
| 0x53 | Catacombs | 0 | 0 | Niche 24 | 356 / 144 |
| 0x54 | Blasted Land | 0 | 0 | Bones 1, Body 1 | 3 / 332 |
| 0x55 | Storm Ship | 1 | 0 | Shutters 6, Rope 3, Spellbook 2, Coal ember 2, Medallion 1 | 4 / 100 |
| 0x56 | Merchant/Pirate Ship | 2 | 0 | Coal ember 2 | 11 / 202 |
| 0x57 | Anti-clock | 0 | 0 | Sarcophagus 2, Bust 1, Mirror 1 | 10 / 178 |
| 0x59 | Temple | 0 | 1 | Chest 1 | 566 / 21 |
| 0x5A | Org.Underground | 0 | 0 | none | 742 / 13 |
| 0x5B | Underbrown | 0 | 0 | none | 323 / 22 |
| 0x64-0x6B | Shadow Square 1-8 | 2 | 8 | Rock 7, Body 5, Bookcase 4, Crate 3, Fan 3, Sarcophagus 1 | 629 / 287 |
| 0x6E-0x72 | Rich Tyr 3-7 | 0 | 20 | Chest 12, Bookcase 8, Table 7, Bell 6, Alhena 5, Portal 4 | 245 / 513 |

**Reworked DS2 regions.** The tile-byte counts from the survey (Tyr 4015 ... VA HQ 11631) mostly come from DSO
renumbering a pruned tile set (Pyramid 130 -> 82 tiles). Comparing the decoded tile pixels cell by cell, and
placements by position:
- **Tyr** 0x32: 947 cells changed, most in the south-west corner (x0-31 y70-97, now a silt channel) and the east
  edge (x112-127 y14-55); 143 DS2 cells blanked, 52 new. 615 placements kept, 224 new (218 are `Wall` segments),
  250 DS2 ones gone.
- **VA Headquarters** 0x33: rebuilt. DS2's 128x98 map is cut to x0-61 y0-81 (5336 DS2 cells blank) and redrawn
  (11073 cells differ); only 6 placements share a spot with DS2 (373 against 750). The new layout is one
  white-walled building of small rooms.
- **Pyramid** 0x34: kept; 69 cells differ (65 blanked, mostly in the south-west), 789 of 834 placements at DS2's
  spots.
- **El's Temple** 0x37: 434 cells changed, a new block in the south-east (x80-111 y70-84) and touches along the
  east and south walls; 187 placements kept, 76 new, 52 gone.
- **Cosmos** 0x44: 1547 cells changed, nearly all in the north half (x16-63 y14-41 and the east strip x96-127
  y0-27, y56-83); 222 new tiled cells; half the placements are new (344 kept, 340 new, 236 gone).
- **UnderTyr** 0x45: 656 cells changed, spread over the south half (x32-127 y42-69 most); 514 placements kept, 332
  new, 284 gone.
- **forest** 0x01: 50 cells (x0-106 y51-68), 9 new and 96 removed placements.

## Music

`tools/dso_music.py` renders the 18 `GSEQ` tracks (ids 1-4, 6-9, 11-20; 78-131 s each) through `music.py`'s General
MIDI route into `extract/dso/music/` (whole + loop slice per track, `README.txt` with lengths and peaks; task
dso-music-preview, 2026-12-10). None has XMIDI branch or loop markers. Which region plays which track is not known:
there is no `RDAT`, no GPL script names music, and the six `PLYL` entries look like track-id lists (`ff`-separated).

## GPL text

Every string of the GPL and MAS scripts, searchable like `work/2e-text` (task dso-gpl-text-index, 2026-12-10).

**Rebuild** (main checkout):

```
.venv/Scripts/python.exe tools/gpl.py extract/dso/game/GPLDATA.GFF -o extract/dso/gpl
.venv/Scripts/python.exe tools/dso_text.py          # --gpl extract/dso/gpl --out extract/dso/text
```

**Output** (`extract/dso/text/`):
- `gplNNN.txt` / `masNNN.txt`: the script's messages in order, `<addr> <op> <text>` (addr = listing address in
  `extract/dso/gpl/gplNNN.gpl`, so a hit can be read in context there).
- `index.txt`: one line per message, `<script> | <regions> | <addr> | <full text>`.

**Method:**
- A message is one string literal. Consecutive `PRINT_STRING` lines on the same channel are joined while the
  previous piece ends in whitespace (the scripts split long text into ~70-character pieces). `"NULL"` and empty
  strings are dropped; whitespace runs are collapsed.
- Regions: MAS N is region N's master (MAS 99 is global and ties nothing). A script is tied to region N when MAS N
  reaches it through `CREATE_*_TRIGGER` set-ups and `CALL_GLOBAL`, transitively. Scripts reached from more than 6
  regions are library code: labelled `shared(K)` and not walked further (found iteratively, most widely reached
  first), otherwise every script a library calls would be tied to every region.

**Counts** (2026-12-10): 367 scripts, 297 with text; 20,174 messages (11,508 of 25+ characters), about 1.0 M
characters: PRINT_STRING 16,531, dialogue menu ENTRY 2,307, STRING_COPY 984, MENU 352. Region labels per script:
193 one region, 14 two, 4 three, 1 five, 10 six, 16 shared, 59 none (unreferenced or reached only through a shared
library). The MAS scripts hold no text (only trigger set-ups).

**Search:**
- `grep -i "altaruk" extract/dso/text/index.txt` (201 messages; the Altaruk captain's are gpl003/gpl004, region 73).
- `grep -E "^\S+ \| ([0-9]+ )*73( [0-9]+)* \|" extract/dso/text/index.txt` for every message tied to region 73
  (also scripts shared by a few regions); then the `.txt` or `.gpl` file for context.
