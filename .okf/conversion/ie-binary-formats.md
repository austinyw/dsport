---
type: architecture
title: "Infinity Engine binary formats"
description: "Writers for IE TIS, MOS, WED, ARE, BAM, TLK, CRE and DLG files (tools/ie/formats.py)."
status: draft
tags: [ie, formats, writers]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-36a672af2973a26915368f1971f0ea82423d4fef
    resource: git:36a672af2973a26915368f1971f0ea82423d4fef
    last_modified: 2026-11-23T18:35:45Z
---

# Infinity Engine binary formats

`tools/ie/formats.py` writes the Infinity Engine files GemRB reads: TIS, MOS, WED, ARE, BAM, TLK, CRE and DLG. It was extended for the new proximity-region output ([Area conversion](/conversion/area-conversion.md)). The TLK is padded past the highest strref the UI asks for ([TRA string tables](/pipeline/tra-string-tables.md)). `tools/ie/gsflags.json` holds flag tables used by the BAF compiler ([BAF compiler](/pipeline/baf-compiler.md)).
