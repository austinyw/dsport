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
- **Build time** (2026-11-27, [faster-builds](/tasks/faster-builds.md)): a full `build_game.py` (a+b) in a worktree took 180 s, now ~105 s (Stage A 122 s -> 75 s), output byte-identical. Most of the time was the dialog drain: `simplify()` re-walked already simplified path conditions (now marked `_Simple` and returned at once), and a TooBig dialog retried 3 identical 12 s attempts when widening could not drop anything (`DialogBuilder.widen_moot`; the drain skips same-(collapse, forks) retries). Remaining cost (FYI): ~12 k file opens (~1.5-3.6 ms each, likely AV scanning), `instances.expand_sources` re-reading every .baf/.d, BIFC zlib (6.6 s, single-threaded). The drain stays sequential (shared .tra order). Builds much slower than this usually mean disk contention from parallel sessions.
- **Installer**: `tools/install.py --game ds1 --source "<DS1 dir>" --gemrb "<GemRB dir>" [--ds2 <dir>] [--work <dir>] [--out <dir>] [--stage all|a|b] [--no-verify]`: checks the GemRB install and the SHA-256 of DSUN.EXE and the GFFs (a different release only warns), dumps the item/monster records to `<work>/extract`, then runs Stage A and B. A clean run from an empty work dir gave output equal to the previous build up to strref numbers, and 33/33 scenarios pass.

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
- Refactor order: 1. ✅ dialogs as `.d` + `strings.tra` (session 2, 125/125 semantically identical); 2. ✅ [ARE as yaml sources](/tasks/plaintext-areas.md); 2b. ✅ [area art as png](/tasks/plaintext-area-art.md); 2c. ✅ [area and creature strings through strings.tra](/tasks/area-strings-tra.md); 3. ✅ [Stage B + install.py](/tasks/installer-stage-split.md); 4. [round-trip test](/tasks/round-trip-test.md).

## History

- 2026-11-23: at the baseline commit the two-stage split was only planned (PLAN.md section 6). Dialog output had been written directly as binary DLG; it was replaced by `.d` + `.tra` sources compiled in stage B, and a semantic diff found the result equivalent ([Dialog verification tools](/testing/dialog-verification-tools.md)).
- 2026-11-23: area scripts were added to stage A (BAF per region, compiled in the build).
