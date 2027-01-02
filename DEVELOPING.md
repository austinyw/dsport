# Developing dsport

dsport ports SSI's *Dark Sun: Shattered Lands* and *Dark Sun: Wake of the Ravager* to [GemRB](https://gemrb.org/) as custom `darksun` / `darksun2` game types. The original Dark Sun engine is not an Infinity Engine game, so dsport reads the local game files and translates them into GemRB-native formats (areas, creatures, items, dialogs, scripts). For playing, see the [README](README.md).

## Build from source

For the player installer and launcher, see [Install and play](README.md#install-and-play). The commands below build a Windows development tree.

You need your own copy of *Shattered Lands* or *Wake of the Ravager* (the GOG releases are tested), [GemRB](https://gemrb.org/) 0.9.6 or newer (the installer downloads 0.9.6 if it finds none; there is no Intel Mac download) and Python 3.

To build *Shattered Lands* on Windows, open PowerShell in `dsport` and run this once.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install numpy pillow
```

Adjust the two folder paths, then build the game.

```powershell
$env:DS_DS1 = "$PWD\..\games\Dark Sun"
$env:DS_GEMRB = "$PWD\..\gemrb-build\ship-096-install"
.\.venv\Scripts\python.exe tools\dump_records.py "$env:DS_DS1" extract\ds1\records
.\.venv\Scripts\python.exe tools\build_game.py
```

Launch the game from the folder above `dsport`.

```powershell
cd ..
& "$env:DS_GEMRB\gemrb.exe" -c dsport\build\darksun-ds1.cfg
```

For General MIDI music, the Windows build downloads FluidSynth automatically. On Ubuntu, run `sudo apt install fluidsynth`. On macOS, run `brew install fluidsynth`. Without FluidSynth, you'll hear AdLib-style music instead.

## Player release

Packaging requires the separate approved artwork listed in [shipped_art.py](tools/release/shipped_art.py). Place those folders under `art/` before packaging. The public source repository excludes this artwork.

To package the installer for your platform, run this in `dsport` with your version number.

```powershell
.\.venv\Scripts\python.exe tools\release\make_release.py 0.1.0
```

The archive `build/release/dsport-<version>-<platform>.zip` includes the installer, the player guide (`tools/release/README-player.md` plus the README's `## Licensing` section), licenses, version details and SHA-256 checksums. It contains no *Dark Sun* game data or voice pack. PyInstaller does not cross-compile: build each platform's zip on that platform.

## Repository layout

- `tools/`: extraction, conversion, GPL-to-DLG/BCS translation, build, and installation.
- `gemrb/override/`: hand-written and generated GemRB override tables and UI assets for the `darksun` game type.
- `gemrb/GUIScripts/darksun/`: custom GemRB GUIScripts for `darksun`.
- `tools/release/`: installer and release packaging.
