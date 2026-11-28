---
type: task
title: 'Outcast dialog explosion (G2010001)'
description: 'Since talk-range-guards the Outcast''s talk G2010001 exceeds the 1500-state budget and is not built: the NPC cannot be talked to.'
status: draft
task_state: done
priority: 1
size: M
depends_on: []
touches: [tools/translate/dlgbuild.py, tools/plain/dsrc.py, tools/plain/dlint.py, tools/ie/formats.py, tests/scenarios/]
tags: [dialog, translator, regression]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T12:00:00Z
---

# Outcast dialog explosion (G2010001)

## Goal
Found by [Dialog portrait gaps](/tasks/dialog-portrait-gaps.md) (2026-11-28): the Outcast (oid 39, D1RG1E, GPL 201 talk handler @0x0001) has no DLG in the build. `todo_rgn1E.txt`: `G2010001: TOO BIG (1500 states, ...)`. It was built before (654 states, `try_dialog.py 1E G2010001` at 1cab13b and 06a317f); it fails from 0c5f318 ([Talk range guards](/tasks/talk-range-guards.md)) on. So in game the Outcast can't be talked to, and the Outcast's portrait (PORT 96) never shows.

**Result (2026-11-28):** G2010001 builds (widen 0, 1146 states) and scenario `outcast_menu` talks to the Outcast, reaches the menu loop (replies appear and disappear with the flags) and shows PORT 96; 56/56 scenarios pass, dlint 0 issues. Three translator changes (details in [Translator internals](/translation/translator-internals.md)): SetGlobal-only transitions are compiled IE_DLG_IMMEDIATE, so their writes aren't stale and a second widening level can drop them; a MENU inside a recursive call of its own loop shares the outer states (`fold_menu`); a state may have at most 4096 transitions (`MAX_TRANS`), since S211067A/S2112F30 otherwise forked 2^15 ways (36 MB each). All .d sources 145.0 → 143.8 MB.

## Context
- GPL 201 @0x005a: `IF RANGE(gname[5], name(-40)) == 999` and `IF RANGE(gname[5], name(-38)) == 999` → `CALL_LOCAL(@01cc)`, else the main talk (@0x0094 on). Before the range guards, the untranslated RANGE was assumed true, so only the @01cc branch was built. Now both are built (`InMyArea`/`StateCheck` triggers), and the main branch explodes.
- The hot spot is the menu loop @0x0b78..0x0e0c: `WHILE lflag[23] == 0` around a MENU of 16 entries, each gated by its own lflag (6, 26, 22, 7, 11, 10, 29, 20, 24, 25, 42, 13, 14, 12, 21, 9). The builder keeps the lflags static, so every combination is a state. With MAX_STATES raised to 6000 it is still TOO BIG (84k runs). WIDEN=0 and COLLAPSE=1 don't help. Most states: `T chunk 201 0x2416` (the rope give @0x23fc, called after every path) and `M chunk 201 0x0b86`.
- [Translator internals](/translation/translator-internals.md): widening, memo budgets, recursion folding.

## Approach
- Find why widening doesn't merge the menu's lflag variants (perhaps the lflags are written inside the entry functions and the menu location gets new static values each pass). Options: widen the menu's entry-flag lflags to runtime globals at the MENU (they already are GLOBALs; the entry triggers can read them), or give a MENU in a WHILE loop its own widening.
- Check that the change shrinks no other dialog wrongly: compare DLG counts/sizes and run all scenarios.

## Done when
G2010001 builds; a scenario talks to the Outcast and reaches its menu (and the shot shows PORT 96); all scenarios pass.

## Depends on
- none
