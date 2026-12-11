---
type: task
title: 'One install: one dialog.tlk holding DS1 and DS2 strings'
description: 'GemRB loads one TLK at startup; write DS1 strings first and DS2 strings from a fixed base strref, shift every DS2 strref the build writes, and dedupe the shared table strings.'
status: draft
task_state: rejected
parent: game-select-one-install
priority: 6
size: M
depends_on: []
touches: [tools/build_game.py, tools/build_ds2.py]
tags: [build, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T16:00:00Z
---

# One install: one dialog.tlk

Split from [game-select-one-install](/tasks/game-select-one-install.md) (step 3).

## Why
The TLK is read once at startup ([gemrb-facts](/engine/gemrb-facts.md), "Two games in one install"). Main's builds (2026-12-10): DS1 `dialog.tlk` 9400 entries, DS2 12794.

## Do
- DS2 strings start at a fixed base (proposal: 100000) rather than right after DS1's last entry, so a DS1 build that adds strings does not move DS2 strrefs in DS2 saves; the gap costs empty entries (about 26 bytes each, ~2.3 MB). Check GemRB 0.9.5 handles empty entries and a large count without slowdown; record the choice in the build concept.
- The offset is applied where the DS2 build allocates strrefs (`build_game.Tlk` as used by `build_ds2.py`), not by patching files afterwards.
- Tables both games share (`classes`, `races`, `clastext`, `racetext`, `strings.2da`, ...) hold one strref per cell: use one string when the texts match; list the cells that differ for [one-install-game-tables](/tasks/one-install-game-tables.md).

## Done when
One built `dialog.tlk` serves both games: a DS2 scenario that checks a dialog line's text and a DS1 one both pass on it.
