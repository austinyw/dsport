---
type: reference
title: "AD&D 2e Dark Sun books"
description: "The user's tabletop PDFs in D:/Downloads/gemrb/2e pdfs/ (Dark Sun books, the 2e Player's Handbook and core supplements) as a rules source: per-page text and a keyword index built by tools/pdf_index.py, and how to query them cheaply."
status: draft
tags: [reference, sources, rules, tokens]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T21:00:00Z
---

# AD&D 2e Dark Sun books

The user's tabletop library (`D:\Downloads\gemrb\2e pdfs\`, the workspace root, outside the repo since 2026-12-06; third-party). **Core 2e rules (added 2026-12-06):** the Player's Handbook `tsr-2101-player-s-handbook` (the 2e revised PHB: p87-88 backstab and Table 30, p156 shields and rear attacks, p181 combat modifiers, p182 natural 20/1, p214 raising the dead, p491 Raise Dead), the PHBR1-11 class and race handbooks, Tome of Magic, the Priest's and Wizard's Spell Compendiums, Encyclopedia Magica, Monster Manual II and a large "complete 2e archive". **`dungeonmastersguide` and `dungeonmastersguideii` are the 3rd-edition DMGs** (threat ranges, crit multipliers), not 2e: never cite them for 2e rules. Dark Sun books: Campaign Setting Revised and Expanded, Complete Gladiator's Handbook, The Will and the Way, Defilers and Preservers, Elves / Thri-Kreen of Athas, Monstrous Compendium I and II, Psionic Artifacts, Dragon Kings, the adventure modules and two novels (Freedom, Marauder of Nibenay). Never commit them or their text; concepts cite book slug and page.

## Building the text
`python tools/pdf_index.py [--force]` (one command, about a minute the first time) runs `pdftotext -layout` once per book, subfolders included (since 2026-12-10: the three Dregoth Ascending parts sit in `2e pdfs\Dregoth Ascending\`; a book's slug comes from its file name alone, and two PDFs with one slug stop the run), and splits on form feeds into `work/2e-text/<slug>/p####.txt` in the **main** checkout (shared by all worktrees). A book is re-extracted only when its PDF changes. It prints pages, pages with text, and index hits per book.

2026-12-10: 98 books, 21,586 pages, 20,629 index lines (the run reports `d-d-4th-edition-bloodsand-arena` and `encyclopedia-magica-volume-iv` as mostly without a text layer). 2026-12-06: 59 books, 17,871 pages, 18,739 index lines. Without a text layer (OCR needed, not done): `encyclopedia-magica-volume-iv`, `priests-spell-compendium-vol-2`, `tsr-2124-phbr6-the-complete-book-of-dwarves`, `wizards-spell-compendium-volume-1`. `AD&D_2E_Planescape_ Planewalker's Handbook.pdf` is damaged (broken xref table): pdftotext gives no text, the tool warns and skips it. The 25 Dark Sun books all have text (3375 pages, extracted 2026-11-26). Blank-ish pages (< 200 bytes) are art and maps.

## Querying
`work/2e-text/index.txt` holds one line per hit: `slug TAB page TAB kind TAB line`. Kinds: `table` (lines starting `Table <n>`), `thief`, `racial`, `proficiency`, `saving`, `thac0`, `hitdice`, `psionic`, `gladiator`, `defiler`, `levellimit`, `experience`; at most 3 lines per kind per page. Grep the index, then read only the page file it names, e.g. `grep -i "thieving skill racial" work/2e-text/index.txt` gives Campaign Setting p167 (Tables XIX-XXI: thieving base scores, racial and Dexterity adjustments).

Known pages (Campaign Setting, `dark-sun-campaign-setting-revised-and-expanded`): p139 Tables III-V racial ability requirements, adjustments, class and level limits; p167 thieving skill tables.

## Pitfalls
- pdftotext sometimes splits letters ("T ABLE XIX"); the caption pattern allows `T\s?able`, other greps may need the same.
- `-layout` keeps two-column text side by side on one line, so a hit line can mix both columns; read the page for the table itself.
- The index is a keyword net, not a table parser: captions inside a column (not at line start) are found only by the other kinds.
