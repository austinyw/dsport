---
type: architecture
title: "Infinity Engine binary formats"
description: "Writers for IE TIS, MOS, WED, ARE, BAM, TLK, CRE and DLG files (tools/ie/formats.py)."
status: draft
tags: [ie, formats, writers]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-36a672af2973a26915368f1971f0ea82423d4fef
    resource: git:36a672af2973a26915368f1971f0ea82423d4fef
    last_modified: 2026-11-23T18:35:45Z
---

# Infinity Engine binary formats

`tools/ie/formats.py` writes the Infinity Engine files GemRB reads: TIS, MOS, WED, ARE, BAM, TLK, CRE and DLG. It was extended for the new proximity-region output ([Area conversion](/conversion/area-conversion.md)). The TLK is padded past the highest strref the UI asks for ([TRA string tables](/pipeline/tra-string-tables.md)). `tools/ie/gsflags.json` holds flag tables used by the BAF compiler ([BAF compiler](/pipeline/baf-compiler.md)).

## TIS tile dedupe (build-size, 2026-11-27)
- Identical 64x64 tiles are stored once: `tis_tiles` splits the canvas and the door secondary tiles and returns the unique tiles plus a TIS index per cell; `write_wed(tile_ids=...)` writes those indexes into the WED tile lookup table (a tilemap entry's start index and count of 1 point into it). A tilemap entry's **secondary** tile is a raw TIS index (WEDImporter passes it straight to `GetTile`), not a lookup-table index.
- Only 42% of the region tiles were unique (padding and repeated ground). TIS went from 1102 MB to 468 MB (215,290 to 91,318 tiles), override from 1.5 GB to 814 MB.
- Every TIS tile still carries its own 1 KB palette (TIS V1 paletted, 20% of each tile). The deduped TIS compress to 30 MB with zlib (a BIFC idea, see [BIFC packaging](/tasks/bifc-packaging.md)).
- Since [BIFC packaging](/tasks/bifc-packaging.md) the area art no longer sits in override/ (next section).

## Area art in BIFC archives (bifc-packaging, 2026-11-27)
- `build_game.pack_area_art` moves each area's `.TIS`, `.MOS`, `SR/HT/LM.BMP` out of override/ into `data/<AREA>.cbf` (BIFC V1.0, zlib in 1 MB blocks) and lists them in chitin.key (`formats.write_bif/write_bifc/write_key`). `DS_BIFC=0` keeps them loose. ARE/WED/BCS stay in override (small; the harness patches AREs).
- A TIS inside a BIF is a **tileset entry** with the TIS header stripped (BIFImporter slices count x 5120 bytes; TISImporter accepts headerless data, TilesCount is unused). Tileset locators are `(i+1) << 14`, file locators the file index; the KEY locator adds `bif index << 20`. KEY bif names use `\`, length includes the NUL, relative to GamePath.
- Sizes: area art 577 MB (160 files) -> 44 MB in 32 archives; override 815 MB -> 239 MB + data 44 MB.
- Runtime: GemRB empties CachePath at every start (Interface.cpp, unless KeepCache) and decompresses a BIFC there on first access, so the cache holds only the areas visited this session (2 areas: 24 MB; all 32: 604 MB). Decompressing all 32 takes 0.7 s in zlib, the largest area (29 MB) 35 ms: no noticeable area load cost. The harness gives each parallel slot its own CachePath.
- Other big parts of the override (2026-11-27): MOS minimaps 123 MB ([task](/tasks/minimap-mos-size.md)), DLG 117 MB ([task](/tasks/dlg-size.md)), BAM 56 MB.
