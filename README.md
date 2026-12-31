# Dark Sun for GemRB

Play SSI's *Dark Sun: Shattered Lands* (DS1) and *Dark Sun: Wake of the Ravager* (DS2) on the [GemRB](https://gemrb.org/) engine, on a modern PC.

The original games run on their own SSI engine. dsport's installer reads the files of **your own copy** of the games and converts them into a game GemRB can run. Nothing from the games is downloaded or included here.

## What you need

- Your own copy of *Dark Sun: Shattered Lands* and/or *Dark Sun: Wake of the Ravager*. The GOG releases are the ones tested; other releases install with a warning.
- [GemRB](https://gemrb.org/) 0.9.6 or newer. If the installer finds none, it downloads the official 0.9.6 release (not on Intel Macs, which have no 0.9.6 download).
- The dsport release zip from the [Releases page](https://github.com/austinyw/dsport/releases). Releases are built for Windows. On Windows nothing else is needed: Python is built into the installer, and FluidSynth (for the General MIDI music) is downloaded for you. On macOS or Linux, build from source for now ([DEVELOPING.md](DEVELOPING.md)).

## Install and play

1. Unzip the release anywhere and keep its contents together (`install.exe` needs `_internal/`, `tools/`, `gemrb/` and `vcruntime/` beside it).
2. Run `install.exe`. It looks for each game in the usual GOG and Steam folders, and for GemRB in the usual places (Program Files, Downloads, Desktop, Documents and Games). It builds every game it finds, each with its own shortcut and saves:
   - both games found: DS1 is built, then DS2 (about 4 + 6 minutes);
   - one found: only that one is built, and the installer says the other was not found;
   - neither found: give the folders yourself, `install.exe --ds1 "<DS1 folder>" --ds2 "<DS2 folder>"` (either or both).

   For a GemRB kept elsewhere, add `--gemrb "<GemRB folder>"`. To build just one game: `install.exe --game ds1` (or `ds2`), or leave one out with `--skip ds2`.
3. Start a game from its desktop or Start-menu shortcut, or with the command the installer prints for it.

`install.exe --help` lists the other options, such as `--res WxH`, `--opl-music` for the original AdLib-style music, and `--no-shortcut`.

## Where your saves are

Everything the installer writes goes to one per-user folder: `%LOCALAPPDATA%\Dark Sun for GemRB` on Windows, `~/Library/Application Support/dsport` on macOS, `~/.local/share/dsport` on Linux.

- Saved games: `saves/` (DS1) and `saves-ds2/` (DS2) in that folder. Back them up before you reinstall.
- To rebuild a game (after a new release, say), run the installer again; your saves stay.

## Contributing

Building from source, the tools, tests and how the port works: see [DEVELOPING.md](DEVELOPING.md).

## Licensing

- **Legcrusher dialogue:** Calvin Rodo of yuan-ti wrote the six alternate lines for Kurzak and Dinos in Shattered Lands (`GplRepairs.cs`, `WithoutLegcrusher` entries 1–6). Copyright (c) 2026 yuan-ti contributors. See the [MIT license and copyright notice](tools/vendor/LICENSE.yuan-ti).
- **Code:** All code in this repository is licensed under the GNU General Public License, version 2 (GPL-2.0), matching GemRB. See [COPYING](COPYING) for the full license text. Vendored third-party parsers under `tools/vendor/` retain their original license (see [tools/vendor/LICENSE.yuan-ti](tools/vendor/LICENSE.yuan-ti)).
- **Dark Sun game assets:** Any assets ported from *Dark Sun: Shattered Lands* or *Dark Sun: Wake of the Ravager* remain the property of their respective owners. This repository does not include or redistribute any original Dark Sun game files; users must supply their own copies of the games.
- **Bundled repository assets:** Original non-code assets bundled in this repository (such as custom UI graphics and layouts in `gemrb/override/`) are licensed under the Creative Commons Attribution-ShareAlike 4.0 International License (CC BY-SA 4.0). See [LICENSES/CC-BY-SA-4.0.txt](LICENSES/CC-BY-SA-4.0.txt) for the full license text.
- **Microsoft Visual C++ runtime:** The Windows release carries Microsoft's redistributable `vcruntime140.dll`, `vcruntime140_1.dll` and `msvcp140.dll`, unchanged, in `vcruntime/`, for PCs that do not have them. They are not part of dsport and stay under Microsoft's license terms.
