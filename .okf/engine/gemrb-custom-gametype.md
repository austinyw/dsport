---
type: architecture
title: "GemRB custom GameType"
description: "The 'darksun' GameType scaffold (GUIScripts, override tables, cfg files) that GemRB loads by type name."
status: draft
tags: [gemrb, gametype, guiscripts]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-36a672af2973a26915368f1971f0ea82423d4fef
    resource: git:36a672af2973a26915368f1971f0ea82423d4fef
    last_modified: 2026-11-23T18:35:45Z
---

# GemRB custom GameType

- `gemrb/GUIScripts/darksun/`: `Game.py`, `GameCheck.py`, `Autodetect.py`, `DSAutoTest.py` (hooks), later `DSDialogUI.py`, `DSEscGuard.py`, `DSHarness.py`. `Game.EnterGame` installs the dialog UI and Esc guard, turns on Always Run ([Movement run mode](/gameplay/movement-run-mode.md)), and starts DSHarness when the `DSHarness` variable is set, otherwise DSAutoTest.
- `gemrb/override/`: `gemrb.ini`, `terrain.2da`, `startare.2da`, `mastarea.2da`, `dsmarker.2da`, `script.2da`, and the id tables ([GemRB id tables](/engine/gemrb-id-tables.md)).
- `darksun-ds1.cfg` and `darksun-ds1-test.cfg`: launch configs pointing at `build/ds1` with `GameType=darksun`, `DebugMode=4`.
- [GemRB reference](/reference/gemrb-reference.md): GemRB 0.9.5 facts the type depends on (custom GameType lookup, DLG evaluation order, RandomNum behaviour).
- Related engine behavior: [Dialog continue window](/engine/dialog-continue-window.md), [Esc guard](/engine/esc-guard.md), [GemRB script execution](/engine/gemrb-script-execution.md).
