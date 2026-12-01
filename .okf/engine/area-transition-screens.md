---
type: concept
title: 'Area transition screens (DS1, DS2)'
description: 'What DS shows and plays while the party changes region, what GemRB offers for it, and the plan for the port.'
status: draft
tags: [art, audio, engine, ds1, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T20:00:00Z
sources:
  - id: engine-quirks
    resource: ref/opends/docs/reference/engine-quirks.md
    title: 'OpenDS: gpl_disk_change_region phases (DS2 ovr18+0x1132)'
  - id: audio-routing
    resource: ref/opends/docs/reference/audio-routing.md
    title: 'OpenDS: speech service, SPCH/INTR templates'
  - id: install-variants
    resource: ref/opends/docs/reference/install-variants.md
    title: 'OpenDS: CD line plays unskippable audio during loading screens'
  - id: gemrb-loadmap
    resource: file:D:/Downloads/gemrb/gemrb-wt/ship/gemrb/core/Game.cpp
    title: 'GemRB Game::LoadMap calls LoadScreen.StartLoadScreen/SetLoadScreen'
---

# Area transition screens (DS1, DS2)

Investigated in task [area-transition-screens](/tasks/area-transition-screens.md) (2026-11-28), from static data only: nothing here was checked against a running original game yet.

## What the originals do
- **Region change** (both games, same architecture): the party TELEPORT to another region saves the old region, loads the new one and runs the region-enter scripts. DS2's `gpl_disk_change_region` runs a **presentation orchestrator** (`FUN_7000_ca93(region)`, ovr18+0x1e63) between the save and the load: "speech prefetch, map draw, entry cinematics", a per-region switch that special-cases regions 0x3E, 0x42, 0x43, 0x44 with cinematic setup (engine-quirks). DS1's loader (ovr21 0x560:0x98) is not decoded this far.
- **DS2 voice lines**: the CD/GOG line ships 117 loose `SPCHn.VOC` (21 739 Hz, 8-bit mono): ids 50, 52–65, 71–94 (no 76), 100–164 (no 114), 200–213 and 300. OpenDS notes that the CD version "plays unskippable CD audio during loading screens". The speech service plays `%sSPCHn.VOC`, or `INTRn.VOC` from the CD for ids under 50 (none shipped).
  - **Hypothesis, unverified:** SPCH50–65 are keyed by the destination region id. DS2's regions are 1, 50–52, 54–63, 65–69 (RGN032 … RGN045 in hex), and SPCH50, 52–65 line up with them (no SPCH51, none for 66–69, an extra SPCH53/64). Lengths: 50: 49 s, 52: 26 s, 53: 15 s, 54: 30 s, 55: 8 s, **56: 145 s, 57: 130 s** (the mines), 58: 9 s, 59: 4 s, 60: 26 s, 61–65: 2–10 s. 71+ and 200+ are probably dialog speech (another id space).
- **DS2 picture**, a candidate: `RESOURCE.GFF` `BMP` 11004 (a clawed hand holding a glowing orb, 320 × 200) and 11015 (the same without the background) look right only with `PAL` 1002. That fits "almost static": two layers or a palette-cycled glow. Not confirmed as the transition screen. The other DS2 full-screen pictures are the intro story (11150–11164 with their own PALs), logos and title (11009–11011), and interface frames.
- **DS1**: no loose speech and no CD audio in the GOG install. No dedicated loading picture found: its full-screen `BMP`s are interface frames (3007, 3009, 11000, 13001), `CINE.GFF` holds only the intro (ACF/BMA), and the 186 × 139 `BMP` 20122+ are region maps. What DS1 shows during a region load is still open.

## What GemRB offers
- `Game::LoadMap(resref, loadscreen)` calls `LoadScreen.StartLoadScreen()` and `SetLoadScreen()` (GUIScripts) only when the map is **not** already cached, then reports progress through `LoadProgress` (10 … 100). The port inherits the demo's `LoadScreen.py`, whose functions are empty, so today an area change shows no load screen at all.
- A load lasts well under a second, but the DS2 lines run up to 145 s. A voice line therefore can't be tied to the load screen's lifetime. It has to play on **area entry**: a sound started from the area's entry script (`PlaySound`/`PlaySequence`) or from a GUIScript area-change hook, and kept playing while the game runs (or blocking input, like the original, if the user wants that).

## Plan for the port
1. Confirm the hypotheses (needs the user's ear or a DOSBox run): [area-transition-confirm](/tasks/area-transition-confirm.md).
2. Picture: a darksun `LoadScreen.py` that shows the DS picture (DS2 art in DS2; DS1's own if it has one, else the same art, since art sets are offered for both games) converted to MOS: [area-load-picture](/tasks/area-load-picture.md).
3. DS2 entry speech: convert SPCH to WAV and play the destination's line on region entry: [ds2-region-entry-speech](/tasks/ds2-region-entry-speech.md) (DS2 port, after DS1).
