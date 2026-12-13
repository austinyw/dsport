# dsport — Dark Sun on GemRB

A port of SSI's *Dark Sun: Shattered Lands* and *Dark Sun: Wake of the Ravager* to run on [GemRB](https://gemrb.org/) as a custom `darksun/darksun2` game type.

Because the original Dark Sun engine is not an Infinity Engine game, `dsport` reads your local Dark Sun game files and translates them into GemRB-native formats.

## Requirements

- A GemRB install (0.9.5 tested).
- Your own legal copy of *Dark Sun: Shattered Lands* or *Dark Sun: Wake of the Ravager* (e.g., GOG release).
- Python 3 with the project's virtual environment (`.venv`, containing `numpy` and `Pillow`).
- - `python -m venv .venv`
- - `.venv/Scripts/python.exe -m pip install numpy pillow`
- Recommended, for the General MIDI music: FluidSynth. Windows: nothing to do, the build downloads it. Linux: `sudo apt install fluidsynth` (or your distribution's package). macOS: `brew install fluidsynth`. Without it the build still works and uses the older OPL2 (AdLib-style) music, and tells you the command to install it. (Tested on Ubuntu 26.04 with its FluidSynth 2.4.8, and on macOS 15.6 (Apple Silicon) with Homebrew's FluidSynth 2.6.3; the build finds Homebrew's copy even when it is not on your PATH.)

## Quick start

From the `dsport/` directory (Windows PowerShell example):

1. Extract record dumps from your *Dark Sun* install:
   ```powershell
   .venv\Scripts\python.exe tools\dump_records.py "..\Dark Sun" extract\ds1\records
   ```
2. Build the GemRB game directory (`build/ds1/`):
   ```powershell
   .venv\Scripts\python.exe tools\build_game.py
   ```
3. Run GemRB from the GemRB install directory:
   ```powershell
   gemrb.exe -c dsport\build\darksun-ds1.cfg
   ```

## Player release

`.venv/Scripts/python.exe tools/release/make_release.py <version>` builds `build/release/dsport-<version>-<platform>.zip` for the platform it runs on: the frozen installer (no Python needed), the tools it runs, `gemrb/`, the licences and a player README (`tools/release/README-player.md` plus the licence section below). It holds no Dark Sun data and no voice pack; `VERSION` and `MANIFEST.txt` (SHA-256 of every file) are inside.

## For agents

For detailed architecture notes, build/test commands, and the task board, see [.okf/index.md](.okf/index.md) and [.okf/reference/repository-layout.md](.okf/reference/repository-layout.md).

## Repository layout

- `tools/` — Extraction, conversion, GPL-to-DLG/BCS translation, build, and play-test harness scripts.
- `gemrb/override/` — Hand-written and generated GemRB override tables and UI assets for the `darksun` game type.
- `gemrb/GUIScripts/darksun/` — Custom GemRB GUIScripts for `darksun`.
- `tests/` — Automated play-test scenarios and test BAF scripts.
- `.okf/` — Project knowledge base (architecture, decisions, reference docs, and task board).

## Licensing

- **Code:** All code in this repository is licensed under the GNU General Public License, version 2 (GPL-2.0), matching GemRB. See [COPYING](COPYING) for the full license text. Vendored third-party parsers under `tools/vendor/` retain their original license (see [tools/vendor/LICENSE.yuan-ti](tools/vendor/LICENSE.yuan-ti)).
- **Dark Sun game assets:** Any assets ported or converted from *Dark Sun: Shattered Lands* or *Dark Sun: Wake of the Ravager* remain the property of their respective owners. This repository does not include or redistribute any original Dark Sun game files or converted assets; users must supply their own copies of the games.
- **Bundled repository assets:** Original non-code assets bundled in this repository (such as custom UI graphics and layouts in `gemrb/override/`) are licensed under the Creative Commons Attribution-ShareAlike 4.0 International License (CC BY-SA 4.0). See [LICENSES/CC-BY-SA-4.0.txt](LICENSES/CC-BY-SA-4.0.txt) for the full license text.
- **Female PC voices:** the build converts clips from the "RPG Voice Starter Pack" by Cici Fyre (https://cicifyre.itch.io/), released under CC0, into the voice sets `female1`-`female3` (`build_game.install_voices`). Put the pack's zip at `extract/voices/RPG Voice Starter Pack.zip` (or unpack it there as `extract/voices/RPG Voice Starter Pack/`); the zip is not in the repository or the release. `install.py` downloads it from OpenGameArt (SHA-256 pinned) into `<work>/extract/voices/`, or takes a copy with `--voices <zip>`. Thanks to Cici Fyre.
