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
- **Stage B (compile)**: `tools/plain/dsrc.py` compiles `.d` to DLG; `tools/plain/baf.py` compiles BAF to BCS ([BAF compiler](/pipeline/baf-compiler.md)).
- **Driver**: `tools/build_game.py` runs stage A, writes `strings.tra`, appends strings to the TLK, compiles dialogs and per-region scripts, sets area scripts, builds missing creatures, and writes the game directory and test cfg. Dev switches: `DS_TRACE` (default on) adds dialog tracing and `DebugMode=4` ([Dialog path tracing](/testing/dialog-path-tracing.md)). `build/`, `work/`, `extract/`, `ref/` and `.venv/` are git-ignored.

## Target architecture (not done yet)

Today `build_game.py` still decodes the GFFs and writes area/actor binaries directly; only dialogs and scripts go through sources. The required split:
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
- Refactor order: 1. ✅ dialogs as `.d` + `strings.tra` (session 2, 125/125 semantically identical); 2. [areas/actors/exits as sources](/tasks/plaintext-areas.md) (actor names still go straight into the TLK); 3. [Stage B + install.py](/tasks/installer-stage-split.md); 4. [round-trip test](/tasks/round-trip-test.md).

## History

- 2026-11-23: at the baseline commit the two-stage split was only planned (PLAN.md section 6). Dialog output had been written directly as binary DLG; it was replaced by `.d` + `.tra` sources compiled in stage B, and a semantic diff found the result equivalent ([Dialog verification tools](/testing/dialog-verification-tools.md)).
- 2026-11-23: area scripts were added to stage A (BAF per region, compiled in the build).
