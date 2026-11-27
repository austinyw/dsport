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
- Other big parts of the override (2026-11-27): MOS minimaps 123 MB ([task](/tasks/minimap-mos-size.md)), DLG 117 MB ([task](/tasks/dlg-size.md)), BAM 56 MB.
