---
type: architecture
title: "GFF container format"
description: "Reader for the Dark Sun GFFI container, its chunk types and image/sound resources."
status: draft
tags: [gff, formats, reader]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-36a672af2973a26915368f1971f0ea82423d4fef
    resource: git:36a672af2973a26915368f1971f0ea82423d4fef
    last_modified: 2026-11-23T18:35:45Z
---

# GFF container format

`tools/gff.py` reads the GFFI container; [Dark Sun data formats](/reference/dark-sun-data-formats.md) notes the RGN, GPLDATA and OBJEX chunk types, image and SCMD layouts, and GPL bytecode. `tools/dsimg.py` and `tools/voc.py` read images and sound; `dump_records.py` and `dump_assets.py` produce browsing dumps and record JSON. GFF is read once at extract time, never at runtime ([Plaintext sources pipeline](/pipeline/plaintext-sources-pipeline.md)).
