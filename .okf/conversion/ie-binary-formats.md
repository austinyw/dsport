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

**GemRB side:** bundle `D:/Downloads/gemrb/gemrb/.okf/data/ie-file-formats.md`, `D:/Downloads/gemrb/gemrb/.okf/architecture/plugin-system.md`, `D:/Downloads/gemrb/gemrb/.okf/references/iesdp.md`; source `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/plugins/` ([map](/engine/index.md#gemrb-side-map)).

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

## Minimap MOS fits the map control (minimap-mos-size, 2026-12-01)
- GemRB's `MapControl` does not scale the minimap: it blits the MOS at its own size, centred in the control and clipped (`MapControl::WillDraw/DrawSelf`). Only markers, fog, viewport box and clicks are converted, by the MOS/area size ratio per axis (`ConvertPointFromGame/ToGame`), so any MOS size lines up; a MOS bigger than the control just loses its edges.
- The port's area map is the demo's `GUIMAP.chu` window 0, control 4 (672x582 at 9,9; `GUIMA.py` replaces it with an `IE_GUI_MAP`). The 1x DS minimaps (about 2048x1578, 1/3 of the area) showed only their middle ~11%.
- `areasrc.fit_minimap` (Stage B, `write_art`) now shrinks the minimap to fit `MAP_CONTROL` (aspect kept, Pillow `BOX` average in RGB, quantized back to the region palette without dither); the source `<AREA>_mini.png` stays 1x. Typical result 672x518. MOS total 122.6 MB -> 14.3 MB raw, 13.3 -> 3.0 MB zlib (in the BIFCs). Scenario `map_window`.
- If the map window ever gets a different size (own CHU, other resolution), change `MAP_CONTROL`.
- Map-note markers (map-note-flags, 2026-12-02): every `IE_GUI_MAP` control loads `FLAG1.bam`; `MapControl` draws a note with `GetFrame(0, color)`, which is frame 0 of **cycle** = note colour (`AnimationFactory::GetFrame(index, cycle)`; a one-cycle BAM with a frame per colour silently gives the fallback 12x10 ellipse), centred on the note (the BAM anchor is ignored), and uses half of frame 0's width as the note click radius. `MapNote::GetColor` has 9 colours (0 black .. 8 dark green; the `SetMapnote` doc says 0-7). DS1 has no map notes, so `tools/mapflags.py` (Stage A) draws 9 13x15 pennants (one cycle each) into `bin/override/flag1.bam`. Scenario `map_window` adds a note and checks no FLAG1 error is logged.

## DLG size (dlg-size, 2026-11-27)
- `write_dlg` stores each distinct trigger/action string once; table entries share the offset (GemRB's DLGImporter reads every entry by offset and length). Transition triggers repeat a lot: G1570001 9.4 MB of trigger text, 2.7 MB distinct.
- The trace line (`SetGlobal("DT<dlg>",…)`, [Scenario format](/testing/scenario-format.md)) makes every action string unique, so in a traced build only triggers dedupe. Untraced (`DS_TRACE=0`) the actions dedupe too.
- Measured on one Stage A run, 1,179 DLGs: traced 117.8 MB → 83.6 MB (with [merged transitions](/translation/translator-internals.md)); untraced 108.5 MB → about 33 MB (computed from the traced files with the trace line removed). G1570001 16.1 → 9.5 MB, G2010001 4.8 → 3.5 MB, S0085710 4.2 MB → 433 bytes. Stage A `.d` sources 120 → 106 MB. 1,122 DLGs came out identical, the other 57 differ only by the merges (checked by decoding both builds).
- The main checkout's build/ds1/override held 2,322 DLGs on 2026-11-27 (files dated 11-23 to 11-26; a fresh build makes 1,179): measure a fresh build, not that folder.

## WED wall polygons (wall-occlusion, 2026-11-29)
- `write_wed` supports `WF_BASELINE` (1), `WF_DITHER` (2), `WF_HOVER` (4), and `WF_COVERANIMS` (8). When `WF_HOVER` is set, `pts[:2]` is the baseline segment and `pts[2:]` is the polygon outline; wall-group binning and the polygon bounding box are computed from `pts[2:]`.
- `Gem_Polygon::Rasterize` allocates `BBox.h - 1` scanlines and clips `y_bot` to `BBox.h - 1`, so `write_wed` writes `max(ys) + 1` as `maxY` in the polygon header to keep the bottom scanline rasterized.
