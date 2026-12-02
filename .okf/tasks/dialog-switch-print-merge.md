---
type: task
title: 'Merge a sentence split by a COMPARE switch into one page'
description: 'PRINT_STRINGs around an IFCOMPARE switch (the halfling''s race insult) become separate one-word dialog pages; build one SAY per branch instead.'
status: draft
task_state: done
priority: 5
size: M
depends_on: []
touches: [tools/translate/dlgbuild.py]
tags: [translator, dialogs, text]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T06:20:00Z
---

# Merge a sentence split by a COMPARE switch into one page

## Goal
A line the GPL prints in pieces with a switch in the middle reads as one page per branch, not as a sentence cut over several pages.

Result (2026-12-02): `dlgbuild.split_text` carries unfinished text through control flow into each case (`flush_prefix` pages it as before on any action, menu or random fork); G0310001's insult is one page per race (scenario race_halfling_insult), cut-sentence pages 817 -> 410, no new TOO BIG, 85/85 scenarios (four renumbered); the rest is [dialog-split-sentence-actions](/tasks/dialog-split-sentence-actions.md).

## Context
Found by [race-field-tests](/tasks/race-field-tests.md): once race tests translated, the halfling's insult (`gpl031@0x0254`, `COMPARE(obj_special(0x25).20)` then `IFCOMPARE(1..8)` each printing `" human"`, `" dwarf"`, ...) is built in `G0310001` as the page "Decency, I see, is too much to expect of a" (s118), then a page with the bare word " human" (s119, one per race), then the rest. Each piece is its own SAY (`dlgbuild.py`). Other switches printing words mid-sentence probably do the same: grep built `.d` files for SAYs that start with a space or a comma (`SAY @2194  // , however, ...` in the same dialog is another case).

## Approach
Where a page's text ends without sentence punctuation and is followed by a text-only branch (no reply, no action) that prints more, join the strings into one TLK entry per path (as the text pipeline joins consecutive PRINT_STRINGs). Watch the state count and the TOO BIG list (resume.md pitfalls).

## Done when
`G0310001`'s insult reads as one page per race ("... too much to expect of a human."), checked in the built `.d` and by a scenario (`race_halfling` already reaches the halfling with a chosen race).

## Depends on
- None
