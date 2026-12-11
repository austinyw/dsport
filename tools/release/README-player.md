# Dark Sun for GemRB {version}

Plays SSI's *Dark Sun: Shattered Lands* (DS1) and *Dark Sun: Wake of the Ravager* (DS2) on the
[GemRB](https://gemrb.org/) engine. This package holds no Dark Sun game data: the installer converts the files of
your own copy of the games on your PC.

## What you need
- Your own copy of *Dark Sun: Shattered Lands* and/or *Dark Sun: Wake of the Ravager* (the GOG release is the one
  checked; other releases install with a warning).
- Nothing else on Windows: no Python is needed, and the installer finds GemRB or downloads the official release
  (0.9.5 or newer) for you. FluidSynth for the General MIDI music is downloaded too.

## Install and play
1. Unzip this folder anywhere and keep its contents together (`install.exe` needs `_internal/`, `tools/` and
   `gemrb/` beside it).
2. Run `install.exe` for DS1, or `install.exe --game ds2` for DS2. The games are found in the usual GOG and Steam
   folders; if yours is elsewhere, add `--source "<game folder>"`. A DS1 install takes about 4 minutes, DS2 about 6.
3. Start the game from the desktop or Start-menu shortcut the installer makes, or with the command it prints.

`install.exe --help` lists the other options (`--gemrb <folder>` to use a GemRB you already have, `--res WxH`,
`--opl-music` for the original AdLib-style music, `--no-shortcut`).

## Where things live
Everything the installer writes goes to one per-user folder: `%LOCALAPPDATA%\Dark Sun for GemRB` on Windows,
`~/Library/Application Support/dsport` on macOS, `~/.local/share/dsport` on Linux.
- Saved games: `saves/` (DS1) and `saves-ds2/` (DS2) in that folder. Back them up before you reinstall.
- The converted games (`ds1/`, `ds2/`), their launch settings (`darksun-ds1.cfg`, `darksun-ds2.cfg`) and a
  downloaded GemRB (`gemrb/`). Run the installer again to rebuild a game; your saves stay.

## About this package
`VERSION` names the release and the source commit; `MANIFEST.txt` lists every file with its SHA-256.
