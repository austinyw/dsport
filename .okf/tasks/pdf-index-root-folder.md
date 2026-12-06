---
type: task
title: 'pdf_index.py: read the tabletop PDFs from the workspace root, skip a damaged PDF'
description: 'The user moved "2e pdfs" to D:\Downloads\gemrb\ and added the 2e Player''s Handbook and core books; pdf_index.py looked in dsport\ and aborted on one damaged PDF.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: []
touches: [tools/pdf_index.py, .okf/reference/tabletop-books.md]
verify_none: 'a text-extraction tool for the rulebooks, no game build input; checked by running it on the whole library'
tags: [tools, rules, sources]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T02:30:00Z
---

# pdf_index.py: read the tabletop PDFs from the workspace root

**Opened (user, 2026-12-06):** "they're there now": the user added the 2e Player's Handbook and other core books to `D:\Downloads\gemrb\2e pdfs\` so the rules tasks can cite them instead of memory.

## Result (2026-12-06, done)
- `pdf_index.py` printed `no PDF folder: D:\Downloads\gemrb\dsport\2e pdfs`: the folder now lives in the workspace root. `PDFS` = `paths.ROOT/2e pdfs`.
- The first run then stopped with `RuntimeError: pdftotext failed` on `AD&D_2E_Planescape_ Planewalker's Handbook.pdf` ("Invalid XRef entry 802"). A non-zero pdftotext exit now prints a warning and keeps whatever pages came out; a book with no pages is skipped (that one gives none).
- Run: 59 books, 17,871 pages, 18,739 index lines; 4 scans need OCR (listed in [AD&D 2e Dark Sun books](/reference/tabletop-books.md)).
- The library's `DungeonMastersGuide.pdf` and `DungeonMastersGuideII.pdf` are 3rd edition (p29: threat ranges, crit multipliers); the reference page says not to cite them for 2e.
- Used at once: the Player's Handbook pages were checked into [combat-crit-no-double](/tasks/combat-crit-no-double.md), [combat-flank-backstab](/tasks/combat-flank-backstab.md) (corrected: a rear attack keeps the defender's Dexterity bonus; only a backstab removes it), [thief-stealth-mode](/tasks/thief-stealth-mode.md) and [raise-dead-con-loss](/tasks/raise-dead-con-loss.md).
