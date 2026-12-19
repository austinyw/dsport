# dsport — Dark Sun on GemRB

A port of SSI's *Dark Sun: Shattered Lands* and *Dark Sun: Wake of the Ravager* to run on [GemRB](https://gemrb.org/) as a custom `darksun/darksun2` game type.

Because the original Dark Sun engine is not an Infinity Engine game, `dsport` reads your local Dark Sun game files and translates them into GemRB-native formats.

## Requirements

You’ll need your own copy of *Shattered Lands* or *Wake of the Ravager*. We’ve tested the GOG releases.

**Just want to play?** Follow the [player installation guide](tools/release/README-player.md). The installer includes Python.

For General MIDI music, the Windows build downloads FluidSynth automatically. On Ubuntu, run `sudo apt install fluidsynth`. On macOS, run `brew install fluidsynth`. Without FluidSynth, you’ll hear AdLib-style music instead.

## Quick start

To build *Shattered Lands* on Windows, install [GemRB](https://gemrb.org/) 0.9.6 or newer (until it is released, a build of its current source; 0.9.6 is the first release with the fixes the port relies on, such as `NextTriggerObject` setting the next trigger's Sender, GemRB #2616) and Python 3. Open PowerShell in `dsport` and run this once.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install numpy pillow
```

Adjust the two folder paths, then build the game.

```powershell
$env:DS_DS1 = "$PWD\..\games\Dark Sun"
$env:DS_GEMRB = "$PWD\..\gemrb-build\ship-install"
.\.venv\Scripts\python.exe tools\dump_records.py "$env:DS_DS1" extract\ds1\records
.\.venv\Scripts\python.exe tools\build_game.py
```

Launch the game from the folder above `dsport`.

```powershell
cd ..
& "$env:DS_GEMRB\gemrb.exe" -c dsport\build\darksun-ds1.cfg
```

## Player release

To package the installer for your platform, run this in `dsport` with your version number.

```powershell
.\.venv\Scripts\python.exe tools\release\make_release.py 0.1.0
```

The archive `build/release/dsport-<version>-<platform>.zip` includes the installer, player guide, licenses, version details and SHA-256 checksums. It contains no *Dark Sun* game data or voice pack.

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
