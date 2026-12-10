---
type: task
title: 'pdf_index.py: read PDFs in subfolders of "2e pdfs" (Dregoth Ascending had no text)'
description: 'The three Dregoth Ascending PDFs sit in their own subfolder, and pdf_index.py only listed the top level, so they had no per-page text; it now walks subfolders.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: []
touches: [tools/pdf_index.py, .okf/reference/tabletop-books.md]
verify_none: 'a text-extraction tool for the tabletop books, no game build input; checked by running it on the whole library'
tags: [tools, sources]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# pdf_index.py: read PDFs in subfolders

**Opened (user, 2026-12-10):** while planning the adventure series, "why doesn't it have extracted text? ... we will want that": Dregoth Ascending (three PDFs in `2e pdfs\Dregoth Ascending\`) had no folder in `work/2e-text/`.

## Result (2026-12-10, done)
- Cause: `main()` listed only `os.listdir(PDFS)`. It now walks subfolders (`find_pdfs()`, top-level books first). The slug still comes from the file name alone, so existing folders keep their names; two PDFs with the same slug stop the run with a message instead of overwriting each other.
- Run: 98 books, 21,586 pages, 20,629 index lines. New: `dregoth-ascending-part-1` (52 pages, 47 with text), `-part-2` (86 / 80), `-part-3` (73 / 67). The only subfolder in the library is `Dregoth Ascending`.
- Used at once: the ending of Part 3 (PDF pp. 32-36) and the Part 1 synopsis (p7: Dregoth breaks off his assault on Raam rather than taking it) were checked into the user's adventure-series plan in `2e pdfs\`.
