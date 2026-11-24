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

## History

- 2026-11-23: at the baseline commit the two-stage split was only planned (PLAN.md section 6). Dialog output had been written directly as binary DLG; it was replaced by `.d` + `.tra` sources compiled in stage B, and a semantic diff found the result equivalent ([Dialog verification tools](/testing/dialog-verification-tools.md)).
- 2026-11-23: area scripts were added to stage A (BAF per region, compiled in the build).
