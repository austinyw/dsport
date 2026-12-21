# Dark Sun for GemRB

Play SSI's *Dark Sun: Shattered Lands* (DS1) and *Dark Sun: Wake of the Ravager* (DS2) on the
[GemRB](https://gemrb.org/) engine, on a modern PC.

The original games run on their own SSI engine. dsport's installer reads the files of **your own copy** of the games
and converts them into a game GemRB can run. Nothing from the games is downloaded or included here.

## What you need

- Your own copy of *Dark Sun: Shattered Lands* and/or *Dark Sun: Wake of the Ravager*. The GOG releases are the ones
  tested; other releases install with a warning.
- [GemRB](https://gemrb.org/) 0.9.6 or newer. Until 0.9.6 is released, that means a build of GemRB's current source.
- The dsport release zip from the [Releases page](https://github.com/austinyw/dsport/releases). Releases are built for
  Windows. On Windows nothing else is needed: Python is built into the installer, and FluidSynth (for the General
  MIDI music) is downloaded for you. On macOS or Linux, build from source for now ([DEVELOPING.md](DEVELOPING.md)).

## Install and play

1. Unzip the release anywhere and keep its contents together (`install.exe` needs `_internal/`, `tools/` and `gemrb/`
   beside it).
2. Run `install.exe`. It looks for each game in the usual GOG and Steam folders, and for GemRB in the usual places
   (Program Files, Downloads, Desktop, Documents and Games). It builds every game it finds, each with its own
   shortcut and saves:
   - both games found: DS1 is built, then DS2 (about 4 + 6 minutes);
   - one found: only that one is built, and the installer says the other was not found;
   - neither found: give the folders yourself, `install.exe --ds1 "<DS1 folder>" --ds2 "<DS2 folder>"` (either or
     both).

   For a GemRB kept elsewhere, add `--gemrb "<GemRB folder>"`. To build just one game: `install.exe --game ds1` (or
   `ds2`), or leave one out with `--skip ds2`.
3. Start a game from its desktop or Start-menu shortcut, or with the command the installer prints for it.

`install.exe --help` lists the other options, such as `--res WxH`, `--opl-music` for the original AdLib-style music,
and `--no-shortcut`.

## Where your saves are

Everything the installer writes goes to one per-user folder: `%LOCALAPPDATA%\Dark Sun for GemRB` on Windows,
`~/Library/Application Support/dsport` on macOS, `~/.local/share/dsport` on Linux.

- Saved games: `saves/` (DS1) and `saves-ds2/` (DS2) in that folder. Back them up before you reinstall.
- To rebuild a game (after a new release, say), run the installer again; your saves stay.

## Contributing

Building from source, the tools, tests and how the port works: see [DEVELOPING.md](DEVELOPING.md).

## Licensing

- **Code:** All code in this repository is licensed under the GNU General Public License, version 2 (GPL-2.0), matching GemRB. See [COPYING](COPYING) for the full license text. Vendored third-party parsers under `tools/vendor/` retain their original license (see [tools/vendor/LICENSE.yuan-ti](tools/vendor/LICENSE.yuan-ti)).
- **Dark Sun game assets:** Any assets ported or converted from *Dark Sun: Shattered Lands* or *Dark Sun: Wake of the Ravager* remain the property of their respective owners. This repository does not include or redistribute any original Dark Sun game files or converted assets; users must supply their own copies of the games.
- **Bundled repository assets:** Original non-code assets bundled in this repository (such as custom UI graphics and layouts in `gemrb/override/`) are licensed under the Creative Commons Attribution-ShareAlike 4.0 International License (CC BY-SA 4.0). See [LICENSES/CC-BY-SA-4.0.txt](LICENSES/CC-BY-SA-4.0.txt) for the full license text.
- **Female PC voices:** the build converts clips from the "RPG Voice Starter Pack" by Cici Fyre (https://cicifyre.itch.io/), released under CC0, into the voice sets `female1`-`female3` (`build_game.install_voices`). Put the pack's zip at `extract/voices/RPG Voice Starter Pack.zip` (or unpack it there as `extract/voices/RPG Voice Starter Pack/`); the zip is not in the repository or the release. `install.py` downloads it from OpenGameArt (SHA-256 pinned) into `<work>/extract/voices/`, or takes a copy with `--voices <zip>`. Thanks to Cici Fyre.
