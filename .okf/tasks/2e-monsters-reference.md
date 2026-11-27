---
type: task
title: '2e monsters reference'
description: 'Index the two Dark Sun Monstrous Compendia by monster name and page so creature conversion can cite stats without reading the books.'
status: draft
task_state: open
priority: 3
size: S
depends_on: []
touches: [tools/pdf_index.py, .okf/reference/2e-dark-sun/]
tags: [reference, monsters, sources, tokens]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T23:45:00Z
---

# 2e monsters reference

## Goal
Split off from [2e rules into OKF](/tasks/2e-rules-extract.md): the Monstrous Compendium and Appendix II (`monstrous-compendium`, `monstrous-compendium-appendix-ii` in `work/2e-text/`) hold the Athasian monster stat blocks. Make a name -> book/page list so a conversion task reads one page per monster.

## Approach
- Extend `tools/pdf_index.py` with a `monster` kind: stat-block header lines (CLIMATE/TERRAIN, FREQUENCY, ... ARMOR CLASS) give the page; the monster name is the page's top caption.
- Write `.okf/reference/2e-dark-sun/monsters.md` with the list only (names, book, page), no stats transcribed beyond what DS1 creatures need.

## Done when
The concept lists the monsters of both books with pages, and a grep finds e.g. the kank and the silk wyrm.
