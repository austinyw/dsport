---
type: reference
title: "AD&D 2e Dark Sun books"
description: "The 25 tabletop PDFs in dsport/2e pdfs/ as a rules source: per-page text and a keyword index built by tools/pdf_index.py, and how to query them cheaply."
status: draft
tags: [reference, sources, rules, tokens]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T21:00:00Z
---

# AD&D 2e Dark Sun books

The user's tabletop library (`dsport/2e pdfs/`, git-ignored, third-party): Campaign Setting Revised and Expanded, Complete Gladiator's Handbook, The Will and the Way, Defilers and Preservers, Elves / Thri-Kreen of Athas, Monstrous Compendium I and II, Psionic Artifacts, Dragon Kings, the adventure modules and two novels (Freedom, Marauder of Nibenay). Never commit them or their text; concepts cite book slug and page.

## Building the text
`python tools/pdf_index.py [--force]` (one command, about a minute the first time) runs `pdftotext -layout` once per book and splits on form feeds into `work/2e-text/<slug>/p####.txt` in the **main** checkout (shared by all worktrees). A book is re-extracted only when its PDF changes. It prints pages, pages with text, and index hits per book.

All 25 books have a text layer (3375 pages, extracted 2026-11-26); no OCR is needed. Blank-ish pages (< 200 bytes) are art and maps.

## Querying
`work/2e-text/index.txt` holds one line per hit: `slug TAB page TAB kind TAB line`. Kinds: `table` (lines starting `Table <n>`), `thief`, `racial`, `proficiency`, `saving`, `thac0`, `hitdice`, `psionic`, `gladiator`, `defiler`, `levellimit`, `experience`; at most 3 lines per kind per page. Grep the index, then read only the page file it names, e.g. `grep -i "thieving skill racial" work/2e-text/index.txt` gives Campaign Setting p167 (Tables XIX-XXI: thieving base scores, racial and Dexterity adjustments).

Known pages (Campaign Setting, `dark-sun-campaign-setting-revised-and-expanded`): p139 Tables III-V racial ability requirements, adjustments, class and level limits; p167 thieving skill tables.

## Pitfalls
- pdftotext sometimes splits letters ("T ABLE XIX"); the caption pattern allows `T\s?able`, other greps may need the same.
- `-layout` keeps two-column text side by side on one line, so a hit line can mix both columns; read the page for the table itself.
- The index is a keyword net, not a table parser: captions inside a column (not at line start) are found only by the other kinds.
