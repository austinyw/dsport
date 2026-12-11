---
type: reference
title: "Reference games"
description: "Install locations of the original Dark Sun games and of the IE games used as compatibility and design references."
status: draft
tags: [reference, install, games]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: notes-md
    resource: git:77ea09f:NOTES.md
    title: "NOTES.md (removed; content moved here)"
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: "PLAN.md §1 (removed)"
---

# Reference games

Games that should run on GemRB or serve as reference points for UI and rules ([Port decisions](/decisions/port-decisions.md)).

| Game | Location |
|---|---|
| Dark Sun: Shattered Lands (DS1, GOG floppy) | `<gemrb root>/Dark Sun/` |
| Dark Sun: Wake of the Ravager (DS2, GOG CD) | `<gemrb root>/Dark Sun 2/` |
| Planescape: Torment EE | `E:\SteamLibrary\steamapps\common\Planescape Torment Enhanced Edition` |
| Icewind Dale EE | `E:\SteamLibrary\steamapps\common\Icewind Dale Enhanced Edition` |
| Baldur's Gate EE | `C:\Steam\steamapps\common\Baldur's Gate Enhanced Edition` |
| Baldur's Gate II EE | `E:\SteamLibrary\steamapps\common\Baldur's Gate II Enhanced Edition` |
| Icewind Dale (not EE) | `E:\games\Icewind Dale Complete` |
| Icewind Dale 2 (not EE) | `E:\games\Icewind Dale 2` |
| Baldur's Gate (not EE, GOG) | `E:\games\Baldurs Gate` |
| Baldur's Gate II (not EE, GOG; BioWare's original engine) | `E:\games\Baldurs Gate 2` |
| Planescape: Torment (not EE, GOG) | `E:\games\Planescape Torment` |

All five classic games are GOG installs (each has a `goggame-*.info` and `CHITIN.KEY`), moved by the user from `D:\GOG Galaxy\Games` to `E:\games` on 2026-12-11 (the empty folders left on D: hold no data; older test tools such as `tools/gemrb_viewport_size_test.py`, `gemrb_hotkey_unregister_test.py`, `gemrb_allpcsdead_iwd_test.py` and `gemrb_cutscene_fade_test.py` still name the old path). Upstream PRs are tested on every one of them that the change can reach (user, 2026-12-10).

The IE games are local copies only: read them for reference (formats, UI layout, how BG2 handles a mechanic), never copy their data into the port.

## Steam release ("Dungeons & Dragons Dark Sun Series")

Location: `C:\Steam\steamapps\common\Dungeons & Dragons Dark Sun Series`. It holds `games\Dark Sun-ENG`, `games\Dark Sun-GER`, `games\Dark Sun 2` (each a DOSBox wrapper: `DOSBOX\`, `*.conf`, `run-*.bat`, `Documentation\`) and a Qt `Launcher\`. Compared file by file (size + MD5) on 2026-12-01:

- **DS1 English** (`games\Dark Sun-ENG\GAME\DARKSUN\`): the same floppy release as GOG. All game data is byte-identical (`DSUN.EXE`, every `*.GFF`, `SOUND_DS.EXE`, the music drivers); `install.py` says "known release". Differences: `CHARSAVE.GFF` (written by play), `DARKSUN.BAT` and `SOUND.BAT` (GOG adds a trailing `exit`). GOG-only: manual/cluebook PDFs, its own DOSBox and `goggame-*` / uninstaller files. The game folder sits two levels below the Steam game root; `install.py --source` accepts `Dark Sun-ENG` or the series root and uses `GAME\DARKSUN` below it (`tools/gamedirs.py`, installer-steam-layout).
- **DS1 German** (`games\Dark Sun-GER\GAME\DARKSUN\`): a localized build; GOG has none. Differs from English in `DSUN.EXE`, `SOUND_DS.EXE`, `DARKSUN.BAT`, `CINE.GFF`, `GPLDATA.GFF`, `RESOURCE.GFF`, `SEGOBJEX.GFF`; the `RGN*.GFF` regions and the music files are identical. Per resource type: `GPLDATA` every `GPL` script and `MAS` (text compiled in); `RESOURCE` all 180 `SPIN` strings, 44/60 `TEXT`, the `FONT`, 31 `ICON`, 7 `BUTN`, 4 `BMP`, 2 `WIND`, `ACCL`; `SEGOBJEX` 162 of 1046 `RDFF` records (names, file size unchanged); `CINE.GFF` is about half the size (7 `ACF` + 7 `BMA` + 1 `BMP` + 1 `PAL` only in English, 2 `ACF`/1 `BMA`/2 `BMP` changed). No speech in DS1, so text, fonts, button/icon pictures and cinematics. `install.py` warns "not the known release" on all four checked files.
- **DS2** (`games\Dark Sun 2\GAME\RAVAGER\` + the CD image beside `GAME\`): game data byte-identical to GOG (all 188 shared files incl. every `*.GFF`, `*.VOC`, `*.FLI`, `DSUN.EXE`). Differences: save/play files (`CHARSAVE.GFF`, `DARKRUN.GFF`, `SAVE01.SAV`), `RAVAGER.BAT`, `SOUND.BAT`. The CD image is the same bytes under another name: Steam `game.bin` + `game.cue` vs GOG `game.gog` + `game.ins` (MD5 `bf4a747c…`, 109 132 800 bytes). The CD audio is the same 40 files, upper-case `MUSIC\TRACK02.OGG`..`TRACK41.OGG` (GOG `music\Track02.ogg`). `tools/cdimage_intr.py` extracts all 43 `INTR*.VOC` from Steam's `game.bin` unchanged. `tools/gamedirs.py` finds the data (`GAME\RAVAGER`), the image (`game.gog`/`game.bin`) and `MUSIC\` case-insensitively beside the data or two levels up; `cdimage_intr.py` and `ds2music.py` use it, so both take any of the GOG folder, the Steam `Dark Sun 2` folder, `GAME\RAVAGER` or the series root.
