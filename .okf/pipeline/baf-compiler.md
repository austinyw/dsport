---
type: tool
title: "BAF compiler"
description: "BAF source to BCS compiler with BCS reader/decompiler (tools/plain/baf.py)."
status: draft
tags: [baf, bcs, compiler]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-fde24901bd74374c685fedaae87362e1698071c3
    resource: git:fde24901bd74374c685fedaae87362e1698071c3
    last_modified: 2026-11-23T22:09:41Z
  - id: session-3e63db86-3ecc-4503-96aa-b3372f5e25a6.jsonl-1402
    resource: session:3e63db86-3ecc-4503-96aa-b3372f5e25a6.jsonl:1402
    last_modified: 2026-11-23T22:20:39Z
  - id: git-b6762d7d33b3896a37cdd6eb36f423920079d7d5
    resource: git:b6762d7d33b3896a37cdd6eb36f423920079d7d5
    last_modified: 2026-11-23T22:21:00Z
  - id: git-69ba504570c6882d7ad8024e4d8d74edde134435
    resource: git:69ba504570c6882d7ad8024e4d8d74edde134435
    last_modified: 2026-11-23T22:28:18Z
  - id: git-3f87f93a6ec0df06bc6b53aee94492e68d0b2a44
    resource: git:3f87f93a6ec0df06bc6b53aee94492e68d0b2a44
    last_modified: 2026-11-23T22:28:49Z
  - id: git-c4180e82e4d6d14f89b3f18a337b137081109b88
    resource: git:c4180e82e4d6d14f89b3f18a337b137081109b88
    last_modified: 2026-11-24T01:07:46Z
  - id: git-fa22e60f895f403270db61a4e5cccd0b94f53281
    resource: git:fa22e60f895f403270db61a4e5cccd0b94f53281
    last_modified: 2026-11-24T03:54:53Z
---

# BAF compiler

- `tools/plain/baf.py` parses BAF, writes BCS, and reads/decompiles BCS for round-trip checks; it mirrors GemRB's own text parser and BCS layout. `tools/ie/gsflags.json` lists merge-string and direct-flag action/trigger names extracted from GemRB source.
- `compile_dir()` compiles `src/baf/*.baf` into override BCS and checks each reads back the same; `build_game.py` calls it and attaches the results as area scripts ([Area conversion](/conversion/area-conversion.md)).
- `@id` integer arguments are resolved through `strings.tra` (`strref=` hook, [TRA string tables](/pipeline/tra-string-tables.md)).
- `decompile` writes nested object functions innermost inside (`NearestEnemyOf(Myself)`, filters stored innermost first); before 2026-12-08 it wrote them inside out (`Myself(NearestEnemyOf)`), found by `tools/roundtrip.py` ([Plaintext sources pipeline](/pipeline/plaintext-sources-pipeline.md)).
- Object rectangles `<object>[l.t.r.b]` are written and read, with a rectangle slot between filters and name; this needs `ADDITIONAL_RECT 1` in `script.2da` ([Party position checks](/translation/party-position-checks.md)).
- Test: `tests/baf/dstest.baf` records results in `BT*` globals; `baf_roundtrip.json` sets it as Player1's override script and checks them (6 behaviours PASS at first; later also the rectangle test, waiting for BTSTEP 7).
