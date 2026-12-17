---
type: reference
title: "Classic IE area backgrounds: the painted-quality reference for area renders"
description: "Where the exported area backgrounds of BG1, BG2, PST, IWD and IWD2 are, how to regenerate them with tools/ie_area_export.py, and a curated list of areas that show the sand, rock, plants, ruins and night lighting the area3d renders should reach. Reference only: never used, copied or shipped in the port."
status: draft
tags: [art, areas, reference, area3d]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
sources:
  - id: games
    resource: "E:/games (GOG classic installs, see reference-games.md)"
    title: "chitin.key, BIFs and override/ of the five classic games, read on 2026-12-12"
---

# Classic IE area backgrounds (reference only)

The user's target for the area3d renders ([area3d-pilot](/tasks/area3d-pilot.md) and its follow-ups) is the
quality of the painted Infinity Engine backgrounds. **Reference only**: look, learn, compare; never copy, trace,
ship or commit any of it (same rule as the DSO dumps). Nothing image-like goes into git.

## Where it is
`D:\Downloads\gemrb\dsport\extract\ie\<bg1|bg2|pst|iwd|iwd2>\` (main checkout, gitignored, 5.1 GB):
- `areas/<WED>.png`: the full background, overlay 0 at frame 0, with water/lava overlays composited under the
  colour-keyed green of the base tiles (as the engine shows them). Doors and animations are in their base state,
  no actors, no BAM animations (fires, banners, some plants are animations and are missing).
- `areas/<WED>N.png`: the night background (BG1 and BG2 only; PST, IWD, IWD2 have none).
- `areas/<AREA>_mini.png` (minimap MOS), `<AREA>LM/HT/SR.png` (light, height, search maps).
- `contact_NN.png`: labelled thumbnails (64 per sheet), `index.json`: per WED the areas using it, worldmap name
  (BG1/BG2/IWD/IWD2 only, sparse), size in px, night yes/no, extras; `summary` holds the counts below.

| game | WEDs in key+override | day exported | night exported | not exported |
|---|---|---|---|---|
| BG1 | 319 (310 day + 9 night) | 308 | 9 | AR1010 (key entry points into AREA110A.bif, which lacks it), AR7200 (no TIS) |
| BG2 | 363 (349 + 14) | 336 | 14 | 13 `XR*` WEDs in `progtest.bif`/`ProgTes2.bif`, which GOG does not ship |
| PST | 123 | 123 | - | - |
| IWD | 173 | 173 | - | - |
| IWD2 | 116 | 116 | - | - |

Image size is WED overlay 0 tiles x 64 by construction (BG2 AR1700: 55x49 tiles = 3520x3136 px). Checked on
2026-12-12: no pure-green (0,255,0) key pixels remain in any day or night image; tile seams checked on a
full-res crop of BG2 AR1700; AR0602 (Irenicus' dungeon), AR0700 (Promenade) look right on the contact sheet.
A side-by-side with NearInfinity was not done (user-run GUI).

## Regenerate
```
.venv/Scripts/python.exe tools/ie_area_export.py "E:\games\Baldurs Gate 2" extract/ie/bg2 [--only AR0602,AR1700] [--no-extras]
```
Read-only on the game folder; reads BIFFV1, BIFCV1.0 (.cbf) and zlib "BIF V1.0", finds BIFs by name anywhere
under the game folder. All five games run in parallel in about 100 s.

## What to learn from (curated)
Open the full PNG, not the thumbnail: the lesson is in the 1:1 texture. Compare a render against a 480x360 crop
of the reference at 1:1, not against a downscaled whole area.

| look | area | what to notice |
|---|---|---|
| Desert sand, open ground | **BG1 AR5600**, BG2 AR6300 (The Oasis) | Sand is never flat: a fine painted grain plus scattered pebbles, small stones with their own tiny shadows, and soft low-contrast patches of darker/redder earth. Grass and scrub come in irregular clumps that fade into the sand (no hard edge). The value range stays mid (no pure white, no black) and warm. |
| Cracked/dune earth, rock outcrop | **PST AR1100**, BG1 AR4500 (Firewine) | Large forms carry strong soft shading (dune slopes light on one side), with a small crackle texture on top; boulders sit in their own cast shadow and break the ground silhouette. Bones and debris are scattered, not centred. |
| Red rock spires, desert town | **BG2 AR5500** (Amkethran) | Long, directional cast shadows give the depth; rock is striated vertically, ground is a different hue than rock, the base of each spire is dark and grounded. |
| Rock and cliff | **BG2 AR1200** (Windspear Hills), BG2 AR1700 (Small Teeth pass), BG1 AR4500 rim | Cliffs are faceted planes with a lit top edge and dark undercut; plant clumps cling at the top edge and at the foot, so cliff edges never read as clean geometry lines. |
| Scrub and plants breaking the ground | **BG2 AR6300**, BG1 AR3800, BG2 AR5200 (Marching Mountains) | Plants are dense, overlapping, each with a contact shadow; trees cast shadows onto the ground in one light direction; leaf masses have many small value changes, never a smooth blob. Ground cover thins gradually around paths. |
| Ruins | IWD2 AR6800 (bridge), **IWD AR9700**, BG2 AR1400 (Temple Ruins) | Masonry is broken irregularly, with rubble spilling onto the ground and stains/moss on stone; walls are lit on one face and dark on the other; vegetation grows over and in front of ruins. |
| Night lighting | **BG2 AR1400 vs AR1400N**, BG2 AR0700 vs AR0700N, BG1 AR0100-AR1300 nights | The night map is a re-render, not a darkened copy: a blue-violet cast, lower contrast in shadow, while light sources (lamps, lit cage tops) keep their warm colour and lit pools. |

DS1/DS2 terrain is closest to BG1 AR5600, PST AR1100 and BG2 AR5500/AR6300: start there.
