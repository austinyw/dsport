---
type: reference
title: "Dark Sun Online: reference data (never ported)"
description: "How Dark Sun Online's data is laid out locally and how to search it; DSO is a reference only, mined for ideas, and none of its text or data is committed or shipped."
status: draft
tags: [dso, reference, gpl]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
sources:
  - id: gpldata
    resource: "D:/Downloads/gemrb/DSO (GPLDATA.GFF, via extract/dso/game)"
    title: "All 298 GPL and 69 MAS chunks, disassembled by tools/gpl.py, indexed by tools/dso_text.py on 2026-12-10"
---

# Dark Sun Online

Dark Sun Online: Crimson Sands (1997 MMO, same GFF engine as DS1/DS2) lives in `D:\Downloads\gemrb\DSO`. It is a
reference only: never ported, nothing shipped, and its text is third-party, so everything derived from it stays under
the gitignored `extract/dso/`. Only methods and counts go into this page.

`extract/dso/game/` is a hard-linked view of its GFFs with `RESFLOP.GFF` linked as `RESOURCE.GFF`, so the DS1/DS2
tools run on it unchanged.

## Music

`tools/dso_music.py` renders the 18 `GSEQ` tracks (ids 1-4, 6-9, 11-20; 78-131 s each) through `music.py`'s General
MIDI route into `extract/dso/music/` (whole + loop slice per track, `README.txt` with lengths and peaks; task
dso-music-preview, 2026-12-10). None has XMIDI branch or loop markers. Which region plays which track is not known:
there is no `RDAT`, no GPL script names music, and the six `PLYL` entries look like track-id lists (`ff`-separated).

## GPL text

Every string of the GPL and MAS scripts, searchable like `work/2e-text` (task dso-gpl-text-index, 2026-12-10).

**Rebuild** (main checkout):

```
.venv/Scripts/python.exe tools/gpl.py extract/dso/game/GPLDATA.GFF -o extract/dso/gpl
.venv/Scripts/python.exe tools/dso_text.py          # --gpl extract/dso/gpl --out extract/dso/text
```

**Output** (`extract/dso/text/`):
- `gplNNN.txt` / `masNNN.txt`: the script's messages in order, `<addr> <op> <text>` (addr = listing address in
  `extract/dso/gpl/gplNNN.gpl`, so a hit can be read in context there).
- `index.txt`: one line per message, `<script> | <regions> | <addr> | <full text>`.

**Method:**
- A message is one string literal. Consecutive `PRINT_STRING` lines on the same channel are joined while the
  previous piece ends in whitespace (the scripts split long text into ~70-character pieces). `"NULL"` and empty
  strings are dropped; whitespace runs are collapsed.
- Regions: MAS N is region N's master (MAS 99 is global and ties nothing). A script is tied to region N when MAS N
  reaches it through `CREATE_*_TRIGGER` set-ups and `CALL_GLOBAL`, transitively. Scripts reached from more than 6
  regions are library code: labelled `shared(K)` and not walked further (found iteratively, most widely reached
  first), otherwise every script a library calls would be tied to every region.

**Counts** (2026-12-10): 367 scripts, 297 with text; 20,174 messages (11,508 of 25+ characters), about 1.0 M
characters: PRINT_STRING 16,531, dialogue menu ENTRY 2,307, STRING_COPY 984, MENU 352. Region labels per script:
193 one region, 14 two, 4 three, 1 five, 10 six, 16 shared, 59 none (unreferenced or reached only through a shared
library). The MAS scripts hold no text (only trigger set-ups).

**Search:**
- `grep -i "altaruk" extract/dso/text/index.txt` (201 messages; the Altaruk captain's are gpl003/gpl004, region 73).
- `grep -E "^\S+ \| ([0-9]+ )*73( [0-9]+)* \|" extract/dso/text/index.txt` for every message tied to region 73
  (also scripts shared by a few regions); then the `.txt` or `.gpl` file for context.
