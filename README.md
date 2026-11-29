# dsport — Dark Sun on GemRB

A port of SSI's *Dark Sun: Shattered Lands* (with *Dark Sun: Wake of the Ravager* planned later) to run on stock [GemRB](https://gemrb.org/) as a custom `darksun` game type.

Because the original Dark Sun engine is not an Infinity Engine game, `dsport` reads your local Dark Sun game files and translates their regions, sprites, actors, items, dialogs, and GPL scripts into GemRB-native formats (ARE, WED, TIS, BAM, CRE, ITM, DLG, BCS, and GUIScripts).

## Requirements

- A stock GemRB install (this port does not modify GemRB).
- Your own legal copy of *Dark Sun: Shattered Lands* (e.g., GOG release).
- Python 3 with the project's virtual environment (`.venv`, containing `numpy` and `Pillow`).

## Quick start

From the `dsport/` directory (Windows PowerShell example):

1. Extract record dumps from your *Dark Sun* install:
   ```powershell
   .venv\Scripts\python.exe tools\dump_records.py "..\Dark Sun" extract\ds1\records
   ```
2. Build the GemRB game directory (`build/ds1/`, never committed or redistributed):
   ```powershell
   .venv\Scripts\python.exe tools\build_game.py
   ```
3. Run GemRB from the GemRB install directory:
   ```powershell
   gemrb.exe -c dsport\build\darksun-ds1.cfg
   ```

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
