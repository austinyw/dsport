---
type: task
title: 'Merge a sentence cut by a random switch'
description: 'A sentence printed in pieces around a RandomNum switch (G0220001 "Goodbye, and may your" + "boots be free of sand." / ...) is still one page per piece: flush_prefix keeps it on the cut page because menu_trans would keep only one case.'
status: draft
task_state: open
priority: 6
size: M
depends_on: []
touches: [tools/translate/dlgbuild.py]
tags: [translator, dialogs, text]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T12:00:00Z
---

# Merge a sentence cut by a random switch

## Goal
A sentence the GPL prints in pieces around a random switch reads as one page per case.

## Context
[dialog-split-sentence-actions](/tasks/dialog-split-sentence-actions.md) lets a carried sentence (`env['prefix']`, `DialogBuilder.split_text` / `prefix_flow`) pass ENDIF and static SetGlobals; the main remaining blocker is a random fork (`has_random` in `_run`'s IF / IFCOMPARE branches), which flushes the prefix as its own page because, moved up into a menu reply, `menu_trans` would keep only one of its alternatives. G0220001 (Dune Trader, region 22) prints "Goodbye, and may your " / "...may your " then a RandomNum COMPARE at 22:0x0758: about 63 fragment pages ("boots be free of sand.", "head be shaded from the sun.", "water skins never run dry."). Debug helper idea: monkeypatch `flush_prefix` to log the instruction that stops the carry (like `try_dialog.py`).

## Approach
Allow the random fork when the run does not feed a menu reply (a text state's continue transitions can hold several RandomNum-guarded alternatives), or let `menu_trans` keep all random alternatives of a reply (one reply per case with the same text is wrong; maybe one reply leading to a hidden state that forks). Check the TOO BIG list, `.d` sizes and G2010001's state count (resume.md).

## Done when
G0220001's farewell reads as one page per random case (a scenario with a fixed RandomNum is hard: at least check the built `.d`), no new TOO BIG dialog.

## Depends on
- None
