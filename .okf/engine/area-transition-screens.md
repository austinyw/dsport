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

Investigated in task [area-transition-screens](/tasks/area-transition-screens.md) (2026-11-28) from static data; the picture, DS1 and timing points were confirmed by the user from play (2026-12-01). Which SPCH line plays where is still being checked by ear.

## What the originals do
- **Region change** (both games, same architecture): the party TELEPORT to another region saves the old region, loads the new one and runs the region-enter scripts. DS2's `gpl_disk_change_region` runs a **presentation orchestrator** (`FUN_7000_ca93(region)`, ovr18+0x1e63) between the save and the load: "speech prefetch, map draw, entry cinematics", a per-region switch that special-cases regions 0x3E, 0x42, 0x43, 0x44 with cinematic setup (engine-quirks). DS1's loader (ovr21 0x560:0x98) is not decoded this far.
- **DS2 voice lines**: the CD/GOG line ships 117 loose `SPCHn.VOC` (21 739 Hz, 8-bit mono): ids 50, 52–65, 71–94 (no 76), 100–164 (no 114), 200–213 and 300. OpenDS notes that the CD version "plays unskippable CD audio during loading screens". The speech service plays `%sSPCHn.VOC`, or `INTRn.VOC` from the CD for ids under 50 (none shipped).
  - **Timing, confirmed (user, 2026-12-01):** the original waits until the line ends before play resumes, which the user finds very tedious when going back and forth between regions.
  - **The transition lines are `INTRn.VOC` on the CD image, confirmed by ear (user, 2026-12-01).** GOG ships the CD as `game.gog` (data track, MODE2/2352, ISO 9660; `game.ins` is its cue sheet) plus the audio tracks as `MUSIC\TrackNN.ogg`. The data track holds `INTR\INTR1.VOC` … `INTR42.VOC` and `INTR49.VOC` (7–25 s each, 22 kHz 8-bit). **INTR1–41: Dregoth's scene-transition lines** (INTR5 is empty, 39–41 about 1 s). **INTR42: an unused outtake** ("yep yeah. dragon king is cool"). **INTR49 (47 s): the very first loading screen of a new game.** `tools/cdimage_intr.py` extracts them. Which id goes with which region is not mapped yet (the presentation orchestrator passes it; static analysis in [ds2-region-entry-speech](/tasks/ds2-region-entry-speech.md)).
  - **SPCH50+ are not transition lines** (the user listened to all of them, 2026-12-01); probably dialog/NPC speech. The old hypothesis, disproved: SPCH50–65 are keyed by the destination region id. DS2's regions are 1, 50–52, 54–63, 65–69 (RGN032 … RGN045 in hex), and SPCH50, 52–65 line up with them (no SPCH51, none for 66–69, an extra SPCH53/64). Lengths: 50: 49 s, 52: 26 s, 53: 15 s, 54: 30 s, 55: 8 s, **56: 145 s, 57: 130 s** (the mines), 58: 9 s, 59: 4 s, 60: 26 s, 61–65: 2–10 s. 71+ and 200+ are probably dialog speech (another id space).
- **DS2 picture, confirmed by the user (2026-12-01):** the clawed hand holding an orb. The orb itself does not move: a progress bar runs left to right along the bottom, and as it advances it fills up the orb while the region loads. The art: `RESOURCE.GFF` `BMP` 11004 (a clawed hand holding a glowing orb, 320 × 200) and 11015 (the same without the background) look right only with `PAL` 1002. The orb fill is probably drawn from 11015 (or a palette range) in step with the bar. The other DS2 full-screen pictures are the intro story (11150–11164 with their own PALs), logos and title (11009–11011), and interface frames.
- **DS2 CD audio tracks** (`MUSIC\TrackNN.ogg`, by ear, user 2026-12-01): 02–21 run 1.5–3 min (music); 22–26 (60 s each) probably the opening credits; 37 the opening cinematic; 38 the cutscene right before entering the inside of the volcano; 39 a Lord Warrior, probably the summoning of the Tarrasque; 41 probably the final boss music; 27–36 and 40 unplaced. **Static analysis (2026-12-01): track = song + 1**; 02–11 combat, 12–21 exploration, 22–36 the DJ's class-2 songs (never played in 1.10: dead code), 37–41 = `1.FLI`–`5.FLI`. Table and code references: [DS2 CD audio tracks](/engine/ds2-cd-audio.md).
- **DS1**: no loose speech and no CD audio in the GOG install. No dedicated loading picture found: its full-screen `BMP`s are interface frames (3007, 3009, 11000, 13001), `CINE.GFF` holds only the intro (ACF/BMA), and the 186 × 139 `BMP` 20122+ are region maps. **Confirmed (user, 2026-12-01): DS1 shows nothing** during a region change; it is less featureful than DS2.

## What GemRB offers
- `Game::LoadMap(resref, loadscreen)` calls `LoadScreen.StartLoadScreen()` and `SetLoadScreen()` (GUIScripts) only when the map is **not** already cached, then reports progress through `LoadProgress` (10 … 100). The port inherits the demo's `LoadScreen.py`, whose functions are empty, so before [area-load-picture](/tasks/area-load-picture.md) an area change showed no load screen at all.
- **What the port does (2026-12-02):** `GUIScripts/darksun/LoadScreen.py` opens a modal window with DS2's picture. For an area change `LoadProgress` is only ever called with 100 (the 10/15/20/70 steps belong to `Interface::LoadGame`), and it reaches any control aliased `LOAD_PROG` through `Control::SetValue`, which fires the control's value-change action: a 1x1 button bound to `Progress` (range 0..100) with `OnChange` is enough, no CHU or Progressbar needed. GUIScript can neither create a Progressbar nor clip a picture, so `tools/loadui.py` renders 11 whole frames (`DSLD<k>.png` 3x, `DSLD<k>S.png` 2x; bar and orb fill at k/10, the unlit orb dimmed) and the script swaps the window background. `LoadProgress` draws the windows *before* setting the value, so the full frame appears on the next normal frame: the script holds it `HOLD_MS` (500) and closes it from a timer (a generation counter keeps an old timer from closing a newer screen). `BMP` 11015 is not the same picture minus the background: it is framed differently (orb further left), so the fill is drawn from 11004 itself. Without a DS2 install no frames are written and nothing shows. **Stock GemRB shows it only for the first area of a game** (new game or loaded save): a party move loads the destination with `loadscreen = false` (`Map::MoveToNewArea`, `Map.cpp:515`, "add a GUIEnhancement bit for this if anyone ever complains we only show the first loadscreen"; `MoveBetweenAreasCore`, `GSUtils.cpp:1409`), so `ChangeMap` later finds the map cached. The route for area changes is the user's choice: [area-change-load-screen](/tasks/area-change-load-screen.md).
- A load lasts well under a second, but the DS2 lines run up to 145 s. A voice line therefore can't be tied to the load screen's lifetime. It has to play on **area entry**: a sound started from the area's entry script (`PlaySound`/`PlaySequence`) or from a GUIScript area-change hook, and kept playing while the game runs. The original blocks until the line ends; the user finds that tedious, so the port plays it over the new region.

## Plan for the port
1. Confirm the hypotheses: picture, DS1 and timing done (2026-12-01); which SPCH lines go with which regions still needs the user's ear: [area-transition-confirm](/tasks/area-transition-confirm.md).
2. Picture: a darksun `LoadScreen.py` that shows the DS2 picture with the progress bar along the bottom filling the orb (DS1 had none; art sets are offered for both games, so DS1 may use the same art) converted to MOS: [area-load-picture](/tasks/area-load-picture.md).
3. DS2 entry speech: extract INTR1–41 from the CD image, convert to WAV and play the destination's line on region entry (not blocking); INTR49 on the first area of a new game: [ds2-region-entry-speech](/tasks/ds2-region-entry-speech.md) (DS2 port, after DS1).
