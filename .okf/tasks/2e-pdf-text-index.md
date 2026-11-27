---
type: task
title: '2e Dark Sun PDFs: text and index'
description: 'Turn the 25 tabletop PDFs in "2e pdfs/" into per-page text under work/ and a compact index of the rules tables in them, without reading the books into context.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [tools/pdf_index.py, .gitignore]
tags: [reference, sources, tokens]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T20:00:00Z
---

# 2e Dark Sun PDFs: text and index

## Goal
User request (2026-11-26): the user's AD&D 2e Dark Sun PDFs (`dsport/2e pdfs/`, 25 books: Campaign Setting Revised, Complete Gladiator's Handbook, Will and the Way, Defilers and Preservers, Elves/Thri-Kreen of Athas, Monstrous Compendium I/II, modules, novels) are a rules source. Make them cheap to query: never read a whole book into context.

Result (2026-11-26): `tools/pdf_index.py` extracts all 25 books (3375 pages, all with a text layer, no OCR needed) and writes a 3242-line index; Campaign Setting p167 holds Table XX: thieving skill racial adjustments. See [AD&D 2e Dark Sun books](/reference/tabletop-books.md).

## Approach
- `tools/pdf_index.py`: `pdftotext -layout` (mingw64, already on PATH) per page into `work/2e-text/<book-slug>/p####.txt`; report books/pages with no text layer (scanned) and leave OCR as a follow-up task if they matter.
- Index: per book, the pages whose text matches table and rules keywords (TABLE, thief/thieving, racial adjustment, proficiency, saving throw, THAC0, hit dice, psionic, gladiator, defiler, level limit) plus table captions, written to `work/2e-text/index.txt` (one line per hit: book, page, caption). Print only counts.
- The PDFs and the text are third-party material: never commit them (`2e pdfs/` and `work/` are git-ignored); concepts cite book and page instead.

## Done when
`tools/pdf_index.py` runs in one command, prints per-book page/text counts, and a grep of the index finds the Campaign Setting's thieving-skill racial adjustments table.
