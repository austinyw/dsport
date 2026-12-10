---
type: architecture
title: "Plaintext sources pipeline"
description: "Two-stage build: translators extract GPL/GFF data into editable plaintext sources, compilers turn them into GemRB files."
status: draft
tags: [pipeline, build, plaintext]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: session-a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl-2565
    resource: session:a8a6b7a9-76f6-4076-859e-9e21fd04e81d.jsonl:2565
    last_modified: 2026-11-23T18:21:50Z
  - id: git-36a672af2973a26915368f1971f0ea82423d4fef
    resource: git:36a672af2973a26915368f1971f0ea82423d4fef
    last_modified: 2026-11-23T18:35:45Z
  - id: git-cdefbc4c26f72646f66298e615b08122996bfce6
    resource: git:cdefbc4c26f72646f66298e615b08122996bfce6
    last_modified: 2026-11-23T18:40:13Z
  - id: git-ff14f47252b9179945d1de45f8ae11662f94117f
    resource: git:ff14f47252b9179945d1de45f8ae11662f94117f
    last_modified: 2026-11-23T18:57:36Z
  - id: git-df9ac586bc25f6ecca5b6e53d6a2dde0809cae95
    resource: git:df9ac586bc25f6ecca5b6e53d6a2dde0809cae95
    last_modified: 2026-11-23T19:06:45Z
  - id: git-69ba504570c6882d7ad8024e4d8d74edde134435
    resource: git:69ba504570c6882d7ad8024e4d8d74edde134435
    last_modified: 2026-11-23T22:28:18Z
  - id: session-24741933-6db6-4803-9c9f-581007d2c142.jsonl-1985
    resource: session:24741933-6db6-4803-9c9f-581007d2c142.jsonl:1985
    last_modified: 2026-11-24T02:45:46Z
---

# Plaintext sources pipeline

The user's requirement: an owner of Dark Sun 1 or 2 runs one script that extracts everything to plaintext and compiles working GemRB files from their own copy; the GFF files are read once at extract time, not on the fly ([GFF container format](/conversion/gff-container-format.md)).

## Stages

- **Stage A (extract/translate)**: the GPL translators ([GPL script translation](/translation/gpl-script-translation.md)) write plaintext sources under `work/ds1/src/`: `dlg/*.d` (WeiDU-style dialogs), `baf/*.baf` (scripts), `text/strings.tra` ([TRA string tables](/pipeline/tra-string-tables.md)), and `todo/` files for untranslated paths.
- **Stage B (compile)**: `tools/plain/dsrc.py` compiles `.d` to DLG; `tools/plain/baf.py` compiles BAF to BCS ([BAF compiler](/pipeline/baf-compiler.md)); `tools/plain/areasrc.py` compiles `areas/<AREA>.yaml` to ARE.
- **Area sources** (`work/ds1/src/areas/<AREA>.yaml`, since 2026-11-26): every ARE field (name, size, crop, flags, area type, script, songs, then one line per entrance, actor, region, door, container). Dumped after the whole area is assembled (actors, exits, dialog assignment, scripts, cell doors), so the yaml is exactly what the ARE gets; 32/32 AREs compiled from it are byte-identical. The format is a YAML subset readable with the standard library (`key: <JSON>`, or `key:` then `  - <JSON>` lines; whole-line `#` comments): PyYAML is not in the venv and the installer should not need it, and JSON flow values are valid YAML, so other YAML tools still read the files. Text fields (door `locked_str`, region `strref`) hold `"@id"` strings of `strings.tra`, never TLK strrefs; `areasrc.load` resolves them through a strref callable and rejects a bare number ([area-strings-tra](/tasks/area-strings-tra.md)).
- **Area art** (since 2026-11-27, [plaintext-area-art](/tasks/plaintext-area-art.md)): next to each yaml, 8-bit palette pngs `<AREA>.png` (tilemap canvas, region palette), `<AREA>_doors.png` (same size, closed door tiles at their places), `<AREA>_mini.png` (1x minimap) and `<AREA>_sr.png` (search map, index = terrain value, a viewing palette); the yaml adds `wed_tiles` and `wed_doors` (name, tilemap indexes). `rgn2area.convert` keeps the art in memory (`area.art`, `.sr`, `.wed_spec`), `add_cell_doors` edits it, `areasrc.dump` writes it and `areasrc.compile_dir` builds TIS/WED/MOS/SR/HT/LM from the files (secondary tiles in order of first appearance in `wed_doors`; HT/LM are flat, made at the SR size). 224/224 area files byte-identical to the direct writer. Png I/O uses Pillow (already in the venv, used by region.py); an edited png must stay mode P. About 43 MB of pngs for DS1.
- **CRE names** (`work/ds1/src/creatures/names.yaml`, since 2026-11-27): `D1C00005: "@6971"` per built CRE. `ActorBuilder.build` writes each CRE with name strref -1, `name_source` registers the names in `ctx.tra` (after the dialog translators, so dialog @ids keep their numbers), and `actors.set_names` writes the strrefs into the CREs (0x08/0x0C) in Stage B. The CREs themselves are still binaries from Stage A ([monsters-full-cre](/tasks/monsters-full-cre.md) and the stage split move them to sources).
- **Driver** (since 2026-11-27, [installer-stage-split](/tasks/installer-stage-split.md)): `tools/build_game.py [a|b]`. `extract()` (Stage A) decodes the GFFs into `work/ds1/src/` (dialogs, scripts, area yaml + art, `strings.tra`, `game.yaml`, and `bin/`: `bin/override/` for what is still written as binaries — CRE, ITM, portraits, rule 2DAs — and `bin/dialog.tlk`); `compile_game()` (Stage B) overlays `patches/ds1/` on src by relative path into `work/ds1/merged/`, then compiles dialogs, scripts and areas, appends strings to the TLK (binary-file strings first, then the .tra) and writes `build/ds1` and the cfgs. Stage B reads no game files. Dev switches: `DS_TRACE` (default on) adds dialog tracing and `DebugMode=4` ([Dialog path tracing](/testing/dialog-path-tracing.md)); `DS_DS1`, `DS_DS2`, `DS_WORK` override the source dirs and work dir (`tools/paths.py`). `build/`, `work/`, `extract/`, `ref/` and `.venv/` are git-ignored.
- **Build time** (2026-11-27, [faster-builds](/tasks/faster-builds.md); 2026-12-04, [build-game-parallel](/tasks/build-game-parallel.md)): a full `build_game.py ab` dropped from 180 s to ~105 s in `faster-builds` (marking simplified formulas `_Simple` and skipping moot `TooBig` retries). As the translator grew to 1,119 script dialogs, serial `ab` reached **340.65 s** (Stage A 295.95 s, Stage B 44.70 s), with `driver.drain` (`DialogBuilder.build`) taking 223.3 s (65.5%). `build-game-parallel` parallelizes both stages with a capped process pool (`BUILD_WORKERS = min(8, cpu_count // 4)`, overridable via `DS_JOBS=1` for serial) so concurrent worker builds do not oversubscribe the machine:
  - Stage A (`translate_game`): one `driver.open_pool` worker pool reused across `driver.translate_regions`, `bafbuild.translate_inits`, and `instances.expand_sources` (13.76 s -> 2.42 s). `driver._drain` runs batches of queued dialogs speculatively in workers (recording side effects and deduplicated local string placeholders) and commits strictly in queue order, falling back to serial for any individual dialog whose replayed return values conflict with an earlier dialog in the batch.
  - Stage B (`compile_game`): one `ProcessPoolExecutor` reused across `dsrc.compile_dir` (15.73 s -> 4.13 s, local string indices remapped to `dialog.tlk` in sorted filename order), `baf.compile_dir` (8.62 s -> 1.40 s, snapshot of known `@id` strrefs with serial fallback for scripts introducing new strings), `areasrc.compile_dir` (3.59 s -> 0.97 s), and `pack_area_art` (6.96 s -> 1.01 s).
  - Result (8 workers): `ab` **340.65 s -> 193.90 s** (-43.1%; Stage A 295.95 s -> 176.53 s, Stage B 44.70 s -> 17.37 s / -61.1%), with 10,836/10,836 output files byte-identical to serial. Remaining Stage A floor is the ~92 s critical path of three sequential `driver.drain` waves in `translate_inits`, each bounded by a ~37 s straggler dialog (`S0244654`, `S02448AC`, `S024B5FA`).
- **Installer**: `tools/install.py --game ds1 --source "<DS1 dir>" --gemrb "<GemRB dir>" [--ds2 <dir>] [--work <dir>] [--out <dir>] [--stage all|a|b] [--no-verify]`: checks the GemRB install and the SHA-256 of DSUN.EXE and the GFFs (a different release only warns), dumps the item/monster records to `<work>/extract`, then runs Stage A and B. A clean run from an empty work dir gave output equal to the previous build up to strref numbers, and 33/33 scenarios pass. **DS2** ([installer-ds2](/tasks/installer-ds2.md), 2026-12-10): `install.py --game ds2 --source "<DS2 dir>" [--ds1 "<DS1 dir>"]` checks DS2's DSUN.EXE, GPLDATA, RESOURCE and OBJEX hashes (`KNOWN['ds2']`, the GOG release), dumps DS2's records to `<work>/extract/ds2/records`, runs `build_ds2.extract` and `compile_game(paths.DS2)` and prints the `darksun-ds2.cfg` launch line; no music synth step (DS2 has no music yet). `--ds1` is optional (DS1's portraits only): `pregens.psi_costs('ds2')` reads the PSP costs from DS2's own DSUN.EXE ([ds2-psionic-costs](/tasks/ds2-psionic-costs.md), 2026-12-10). A clean run (empty work and out, no dev extract) passed ds2_new_game, ds2_walk, ds2_door, ds2_exit_d2rg01 and ds2_intro with `DS_OUT`/`DS_WORK` pointing at it. Like the DS1 install, it makes no female PC voices: the voice pack is only in the dev extract ([installer-voice-pack](/tasks/installer-voice-pack.md)). **Player defaults** ([installer-player-defaults](/tasks/installer-player-defaults.md), 2026-12-10): with no path options the games are detected (`gamedirs.detect`: GOG registry and folders, then every Steam library), and an unpacked release (no `.git`) installs to `paths.user_data_dir()` and makes desktop/Start-menu launchers (`tools/shortcut.py`); a checkout keeps `build/` and `work/`.
- **Frozen installer** ([installer-standalone-exe](/tasks/installer-standalone-exe.md), 2026-12-10): `tools/release/freeze_installer.py` makes `<OUT>/release/dsport-installer-<platform>/`: `install.exe` + `_internal/` (PyInstaller 6.22.3 one-folder: Python 3.13, numpy, Pillow and every stdlib module a `tools/` file imports, found with `ast`) beside copies of `tools/`, `gemrb/`, `COPYING`, `LICENSES/`, `README.md`. The tools stay `.py` sources because the build reads them (`build_game._rules_data`), `install.py` starts `dump_records.py` by `sys.executable` and Stage B spawns a `ProcessPoolExecutor`: the entry `tools/release/frozen_main.py` makes the exe run `tools/install.py`, or any `<script>.py` it is given (so `sys.executable` acts as Python), after `multiprocessing.freeze_support()`. `paths.CHECKOUT` is then the release folder (no `.git`: player defaults apply). PyInstaller lives in its own uv venv (`<OUT>/freeze/venv`), not `.venv`; its licence (GPL-2.0 with the bootloader exception) puts no terms on the frozen app. Checked on Windows with Python, the venv and uv removed from PATH and `PYTHON*`/`VIRTUAL_ENV` unset: `sys.path` held only `_internal` and the script folder, a DS1 install took 3 min 43 s and a DS2 one 5 min 21 s (both exit 0), and `start_menu` and `ds2_new_game` passed on their output (`DS_OUT` pointing at it). Not yet run on a PC or account that never had Python ([installer-frozen-clean-account](/tasks/installer-frozen-clean-account.md)). Linux/macOS: run the script on that OS (no cross-freezing; [multi-platform-builds](/tasks/multi-platform-builds.md)).
- **Release zip** ([release-zip](/tasks/release-zip.md), 2026-12-10): `tools/release/make_release.py <version> [--installer DIR] [--out DIR] [--allow-dirty]` freezes the installer (or reuses `--installer`) and writes `<OUT>/release/dsport-<version>-<platform>.zip`, one folder holding `install.exe` + `_internal/`, the git-tracked `gemrb/`, `LICENSES/`, `COPYING`, only the tools the installer runs (the import closure of `install.py`, whole package dirs, plus tool and data files named by a bare-file-name string constant such as `'dump_records.py'` or `'portrait_genders.txt'`: 75 of 155 tracked tool files), a player `README.md` (`tools/release/README-player.md` + README.md's `## Licensing` section, the source of truth), `VERSION` (version, commit, platform, date) and `MANIFEST.txt` (SHA-256 and size of every file). It refuses a dirty tree, refuses if pruning would drop a `rules.<NAME>` reader that `build_game._rules_data` exports (so a release builds the same rule tables as a checkout), and `check_contents` refuses any `.okf`/`tests`/`work`/`extract`/`ref`/`build`/`voices` path, the harness and session/worker tools, and Dark Sun data (GFF, DSUN.EXE, VOC, TLK, compiled IE files). No voice pack: the user decided (2026-12-10) that install.py fetches it from its source ([installer-voice-pack](/tasks/installer-voice-pack.md)). Run it on each platform for that platform's zip.
- **Round-trip test** (since 2026-12-08, [round-trip-test](/tasks/round-trip-test.md)): `tools/roundtrip.py [--ds2]` runs Stage B again into a fresh `$DS_OUT` (`build/roundtrip`) and compares every file of the game directory with the current build byte for byte (same sources in, same game out), then decompiles every BCS and DLG Stage B wrote back to BAF and D (`baf.decompile`; `dsrc.write_d` through a .tra table) and compiles them again, which must give the same bytes. GemRB demo files copied unchanged are skipped. DS1 2026-12-08: 7432/7432 files identical, 701 scripts and 1363 dialogs round-trip, zero differences; DS2: 7567/7567, 916 scripts, 1735 dialogs, zero. Its first runs found two bugs: `baf.decompile` wrote nested object functions inside out, and Stage B copied the dialog button labels into strrefs 9371/9372 after adding its strings, which overwrote two DS2 dialog strings once DS2's TLK passed 9372 (now `Tlk.reserved`; scenario `ds2_tlk_reserved_labels`). Areas, stores and art are checked by the rebuild only (no binary readers to decompile with). Exit 1 on any difference.

## Target architecture

The stage split is done; what remains is moving the `bin/` binaries (CRE, ITM, portraits, rule tables) to plaintext sources ([monsters-full-cre](/tasks/monsters-full-cre.md) and after). The design:
```
Stage A  extract (needs the user's game files; deterministic, re-runnable)
  GFF ─► work/<game>/src/
           text/strings.tra       @id = ~text~         (WeiDU .tra style)
           dlg/*.d                dialogs, WeiDU D syntax using @ids
           baf/*.baf              area/region/creature scripts (BAF source)
           areas/<area>.yaml      crop, entrances, actors(+dialog), exits, trigger regions
           art/... png, snd/... wav, palettes json, records json
           todo/*.txt             untranslated GPL with the original disassembly
Stage B  compile (no game files needed; only src/ + port content)
  src/ + dsport/gemrb/ (UI, 2DAs, ids) + dsport/patches/<game>/ (hand edits that override src by name)
       ─► game dir (chitin.key, override/, dialog.tlk) + cfg
install.py --game ds1 --source "<GOG dir>" --gemrb "<GemRB dir>"  = verify install → A → B → deploy GUIScripts → cfg
```
- Compilers (Python, no WeiDU dependency; output stays WeiDU/NearInfinity compatible): .tra → TLK, D subset → DLG, BAF → BCS, area yaml + png → ARE/WED/TIS/SR/HT/LM/MOS, png → BAM.
- Hand edits live in `patches/` and survive re-extraction. Validation: OpenDS `verify-install` + source hashes. Distribution: dsport code only (a zip, or a GitHub repo with a bundled-Python exe later).
- Refactor order: 1. ✅ dialogs as `.d` + `strings.tra` (session 2, 125/125 semantically identical); 2. ✅ [ARE as yaml sources](/tasks/plaintext-areas.md); 2b. ✅ [area art as png](/tasks/plaintext-area-art.md); 2c. ✅ [area and creature strings through strings.tra](/tasks/area-strings-tra.md); 3. ✅ [Stage B + install.py](/tasks/installer-stage-split.md); 4. ✅ [round-trip test](/tasks/round-trip-test.md).

## History

- 2026-11-23: at the baseline commit the two-stage split was only planned (PLAN.md section 6). Dialog output had been written directly as binary DLG; it was replaced by `.d` + `.tra` sources compiled in stage B, and a semantic diff found the result equivalent ([Dialog verification tools](/testing/dialog-verification-tools.md)).
- 2026-11-23: area scripts were added to stage A (BAF per region, compiled in the build).
