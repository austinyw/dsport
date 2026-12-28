# Dark Sun for GemRB {version}

Plays SSI's *Dark Sun: Shattered Lands* (DS1) and *Dark Sun: Wake of the Ravager* (DS2) on the
[GemRB](https://gemrb.org/) engine. This package holds no Dark Sun game data and no GemRB: the installer
converts the files of your own copy of the games on your PC.

## What you need
- Your own copy of *Dark Sun: Shattered Lands* and/or *Dark Sun: Wake of the Ravager* (the GOG release is the one
  checked; other releases install with a warning).
- [GemRB](https://gemrb.org/) 0.9.6 or newer. The installer looks for it in the usual places (Program Files, your
  Downloads, Desktop, Documents and Games folders); if it finds none, it downloads the official 0.9.6 release. For a
  GemRB kept elsewhere, add `--gemrb "<GemRB folder>"` to the command.
- Nothing else on Windows: no Python is needed, and FluidSynth for the General MIDI music is downloaded for you.

## Install and play
1. Unzip this folder anywhere and keep its contents together (`install.exe` needs `_internal/`, `tools/`,
   `gemrb/` and `vcruntime/` beside it).
2. Run `install.exe`. It looks for each game in the usual GOG and Steam folders and builds every one it finds,
   each as its own game with its own shortcut and saves:
   - both games found: DS1 is built, then DS2 (together about a quarter of an hour on a fast PC,
     longer on an older one);
   - one found: only that one is built, and the installer says the other was not found;
   - neither found: nothing is built; give the folders yourself, `install.exe --ds1 "<DS1 folder>" --ds2 "<DS2 folder>"`
     (either or both).

   It shows the step, how much is done and roughly how long is left; you can use the PC meanwhile.
   If one game fails to build, the other is still built and the installer ends with an error naming the failed one.
   To build just one game: `install.exe --game ds1` or `--game ds2` (with `--source "<game folder>"` if it is not
   found), or leave one out with `--skip ds2`.
3. Start a game from its desktop or Start-menu shortcut, or with the command the installer prints for it.

`install.exe --help` lists the other options (`--gemrb "<folder>"` to name the GemRB to use, `--res WxH`,
`--opl-music` for the original AdLib-style music, `--no-shortcut`).

## Where things live
Everything the installer writes goes to one per-user folder: `%LOCALAPPDATA%\Dark Sun for GemRB` on Windows,
`~/Library/Application Support/dsport` on macOS, `~/.local/share/dsport` on Linux.
- Saved games: `saves/` (DS1) and `saves-ds2/` (DS2) in that folder. Back them up before you reinstall.
- The converted games (`ds1/`, `ds2/`) and their launch settings (`darksun-ds1.cfg`, `darksun-ds2.cfg`). Run the
  installer again to rebuild a game; your saves stay.
- `install.log`: everything the last install did. If an install fails, the installer says why and names this file.

## About this package
`VERSION` names the release and the source commit; `MANIFEST.txt` lists every file with its SHA-256.
