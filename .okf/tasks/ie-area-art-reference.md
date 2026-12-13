---
type: task
title: 'Reference: export every classic IE game''s area backgrounds as PNGs (the painted look the area renders aim for)'
description: 'Read-only export of the full area background (WED + TIS stitched) of BG1, BG2, PST, IWD and IWD2 (GOG, E:\games) into extract/ie/<game>/areas/, with a contact sheet per game and a reference page, so sessions working on area3d see the painting quality the user wants.'
status: draft
task_state: done
priority: 4
size: M
depends_on: []
touches: [tools/ie_area_export.py, .okf/reference/ie-area-art.md]
tags: [art, areas, reference]
verify_none: 'reference export only: a standalone read-only tool and a reference page; no game build input, scenario or harness change'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T23:30:00Z
---

# Reference: the classic IE games' area backgrounds as PNGs

## Why (user, 2026-12-12)
The area3d renders (see [area3d-pilot](/tasks/area3d-pilot.md): "a lot of missing plants", "poorly rendered sand") need a target. The user wants the painted backgrounds of the Infinity Engine games as a **reference for the quality of output wanted**, so Claude sessions learn what painted terrain, sand, plants, rock and lighting look like without the user reviewing weak renders. **Reference only: never used, shipped or copied into the port** (same rule as the DSO dumps, memory "DSO is reference only").

## Scope (user)
- Games: the 5 classic (non-EE) GOG installs only: `E:\games\Baldurs Gate`, `Baldurs Gate 2`, `Planescape Torment`, `Icewind Dale Complete`, `Icewind Dale 2` (paths in [reference games](/reference/reference-games.md)). No EE games.
- Most important: the **full area background image** per area. Less important (do if cheap, after the backgrounds): the night version (`<WED>N`), the minimap MOS, the light/height/search BMPs.
- Counts from `chitin.key` (2026-12-12): WED 318 / 363 / 123 / 173 / 116 (BG1 / BG2 / PST / IWD / IWD2).

## Do
- `tools/ie_area_export.py GAMEDIR OUTDIR` (standalone, read-only on the game folder; reuse the KEY/BIF reading in `tools/ie_area_reverb_scan.py`, also handle `override/` and compressed `BIFC`/`.cbf` BIFs if a game has them):
  - WED: overlay 0's width/height in tiles and its tilemap (primary tile index per cell, via the tile index lookup); TIS palette tiles (64x64, 256-colour palette per tile) stitched into one RGB PNG per WED, named `<WED>.png`. Skip the door/animation overlays (the base state is enough).
  - Then, as time allows: `<WED>N.png` night versions where the WED exists, `<AREA>_mini.png` from the MOS of the same name, the LM/HT/SR BMPs copied as PNG.
- Output: `D:\Downloads\gemrb\dsport\extract\ie\<bg1|bg2|pst|iwd|iwd2>\areas\` (main checkout; `extract/` is gitignored, nothing image-like is committed). Expect several GB in total; D: had 83 GB free.
- Per game a contact sheet (`extract/ie/<game>/contact_*.png`: thumbnails labelled with the area code and, if cheap, the area name from the worldmap/strings) and an `index.json` (area, WED, size in px, night yes/no).
- Spot-check a few areas against NearInfinity (`C:\Users\austi\AppData\Local\NearInfinity\NearInfinity.exe`, user-run GUI; a worker must not open it on the user's screen): compare against a known area (e.g. BG2 AR0602) visually, and check the pixel size equals WED tiles x 64.
- Write `.okf/reference/ie-area-art.md`: where the export is, how to regenerate it, and a short curated list of areas that best show what the area renders should learn (desert sand, rock and cliff, scrub and plants, ruins, night lighting), with what to notice in each (painted texture, value range, edge treatment, how plants break up the ground). Link it from the area3d tasks (`area3d-pilot-plants`, `area3d-cliff-geometry`, `area3d-from-layout`, `area3d-pilot-landmarks`) as a `reads:` entry, so their sessions see it first.

## Done when
Every classic game's area backgrounds are exported (counts in the result match the WED counts, minus any WED without a TIS, listed), the contact sheets exist, and the reference page is linked from the area3d tasks.

## Result (2026-12-12)
Result: all five classic games exported by `tools/ie_area_export.py` into `extract/ie/<game>/` (5.1 GB, ~100 s for all five in parallel): BG1 308/310 day + 9/9 night (AR1010: dangling key entry, AR7200: no TIS), BG2 336/349 + 14/14 (13 `XR*` WEDs live in `progtest.bif`/`ProgTes2.bif`, not shipped by GOG), PST 123/123, IWD 173/173, IWD2 116/116; plus minimap MOS and LM/HT/SR PNGs, contact sheets (5/6/2/3/2) and `index.json` per game. Water/lava overlays are composited under the green colour key (0 key-green pixels left in any image). Reference page `.okf/reference/ie-area-art.md` (counts, regeneration, curated areas with what to notice), linked as `reads:` from area3d-pilot-plants, area3d-cliff-geometry, area3d-from-layout and area3d-pilot-landmarks. Not done: a side-by-side with NearInfinity (user-run GUI); checked instead by size = tiles x 64, a full-res seam crop of BG2 AR1700 and the AR0602/AR0700 thumbnails.
