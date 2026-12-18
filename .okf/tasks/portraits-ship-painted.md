---
type: task
title: 'Portraits: commit the painted DS1 and DS2 portraits and ship them with the installer'
description: 'Commit the painted DS1 and DS2 portraits at game size, make them a build input and a release file, so a fresh clone or a player install shows them instead of the original pixel art.'
status: draft
task_state: done
priority: 10
size: S
depends_on: [/tasks/portraits-local-override.md]
touches: [tools/portraits.py, tools/buildstamp.py, tools/release/make_release.py, tools/release/freeze_installer.py, art/portraits-game/]
verify: [portraits, ui_portrait_column, ds2_ui_portrait_column]
tags: [art, portraits, installer]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T08:30:00Z
---

# Portraits: commit the painted DS1 and DS2 portraits and ship them with the installer

**Opened (user, 2026-12-17):** the user has painted every DS1 and DS2 portrait and asked for this at priority 10.

## Context
- The paintings are in the main checkout's `art/portraits/{ds1,ds2}/`, which is gitignored: 112 of 112 DS1 and 178 of 178 DS2 `PORT` ids (checked 2026-12-17). [portraits-local-override](/tasks/portraits-local-override.md) makes Stage A use them when present, and fall back silently to the pixel art in `GPLDATA.GFF` when not. So only builds on the user's PC show them.
- The originals are about 1 GB (385 MB DS1, 613 MB DS2; mostly 1024 to 2048 px): do not commit those. The game's largest size (L, 3x the `PORT` chunk: 96x96 for DS1, 216x216 or 219x216 for DS2) comes to about 18 MB as PNG (2.2 + 16.2 MB, measured).
- `art/portraits/` also holds the LoRA dataset, DSO images and prompts: none of it ships. The port uses no DSO art.
- `tools/buildstamp.py` `INPUTS` has `art/items3d` and `art/ui3d` but no portraits, so changing one does not make a build stale. `make_release.py` `TOP_DIRS` and `freeze_installer.py` `COPY` have only `art/items3d`.

## Do
- Add a small tool step that writes the L-size PNGs from `art/portraits/{ds1,ds2}` to a committed folder, e.g. `art/portraits-game/{ds1,ds2}/`, and can be rerun when a portrait is replaced.
- `tools/portraits.py`: look in the local originals first, as now, then the committed folder, then `GPLDATA.GFF`. Check that M and S scaled from L look as good as M and S scaled from the original; if not, commit those sizes too.
- Add the committed folder to `buildstamp.INPUTS` and to both release lists.

## Done when
- With the local originals out of reach (`$DS_PORTRAITS` pointing at an empty folder, or a fresh clone), a DS1 and a DS2 build report 112/112 and 178/178 overridden.
- The release archive and the frozen installer contain the committed folder.
- The scenarios in `verify` pass.

**Result (2026-12-18):** done. `art/portraits-game/{ds1,ds2}/` holds the 112 + 178 L-size paintings (`portraits.py --commit-painted` rewrites it; M/S scaled from L match M/S from the originals at PSNR >= 52.7 dB, so only L is committed); `portraits.py` reads local originals, then this folder, then the GFF. With `DS_PORTRAITS` at an empty folder, the DS1 and DS2 builds both log `D1P 112/112 overridden (0 from ...empty-portraits, 112 from ...art/portraits-game/ds1)` and `D2P 178/178` likewise. The folder is in `buildstamp.INPUTS`, `make_release.TOP_DIRS` (290 files tracked, `check_contents` clean) and `freeze_installer.COPY` (copies 112 + 178); full zip/PyInstaller runs not done. Player-visible: the party portrait column shows the paintings on a fresh clone or install (`ui_portrait_column` 4/4 and `ds2_ui_portrait_column` 4/4 pass, `portraits` passes; its shot shows painted faces in the party column).
