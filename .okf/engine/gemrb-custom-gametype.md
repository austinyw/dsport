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
- **Generic modules shadow ours**: `GUIScripts/Main.py` imports the generic `GameCheck` (and whatever it pulls in) before GemRB inserts `GUIScripts/darksun` into `sys.path`, so a darksun copy of such a module is never loaded by import. `Game.py` therefore reloads `GameCheck` in place at import (`UseOwnGameCheck`); until session 7 `IsGemRBDemo()` was false in-game and the inventory crashed in the paperdoll code. Per-game modules with no generic copy (`GUIINV.py`, `Game.py`, `Start.py`) load from darksun normally.
- **Replacing a generic module the engine calls**: the engine opens a store with `GUISTORE.OpenStoreWindow` (Interface.cpp RunFunction, a plain `PyImport_ImportModule`), and the generic `GUISTORE.py` shadows any darksun copy. `Game.py` (`UseOwnStore`) puts our `DSStore` into `sys.modules["GUISTORE"]` at import instead; works on a stock install since nothing in GemRB's folder changes. Same trick for any other generic module we must replace.
- `gemrb/GUIScripts/darksun/DSStore.py` + `gemrb/override/guistore.chu` (written by `tools/storeui.py`; its art `storewin.png`/`dsstbtn.bam` is built by `storeui.art` in Stage A): the store window, one BG2-style shopping view (stock left, selected character's backpack right, Buy/Sell/Done, party gold). The generic GUISTORE needs BG2's CHU windows and strrefs, so it is not reused. Its prices follow `GUISTORE.GetRealPrice` minus feats and reputation. Harness: a `py` step calls `GUISTORE.HarnessTrade(resref, stock)` (row click + Buy/Sell handlers; the harness cannot click GUI controls); scenario `store_window`. Look (store-window-look, 2026-12-01): DS1 has no separate shop screen, it trades in its inventory screen (RESOURCE.GFF WIND 13500, title "SELL", BUTN 13300 DROP / 13302 SPLIT / 13303 MORE / 13304 SELL; backdrop BMP 13001, item grid BMP 13008, chest/bag/parchment panels BMP 13002/13003/13005). We keep the BG2 layout and dress it in that art: BMP 13001 nine-sliced at scale 2 as the window, the dialog stone (BMP 3007) darkened as list panes, BMP 10001 as the title bar, BMP 5016 as the Buy/Sell/Done button BAM, DS orange/yellow text. Still the demo's: INVSLOTB item slots and SCRLBAR1 scrollbars (DS draws items on the 13008 grid and pages with MORE instead of scrolling); BMP 13001's outer ragged band is dark red (PAL 1000 index 16), unconfirmed against the running original.
- `gemrb/GUIScripts/darksun/GUIINV.py`: the demo inventory plus a LEGS slot button ([Item conversion](/conversion/item-conversion.md)).
- `gemrb/override/`: `gemrb.ini`, `terrain.2da`, `itemtype.2da`, `slottype.2da`, `effects.ids` (GemRB's bg2 copy), `startare.2da`, `mastarea.2da`, `dsmarker.2da`, `script.2da`, and the id tables ([GemRB id tables](/engine/gemrb-id-tables.md)).
- `build/darksun-ds1.cfg` and `build/darksun-ds1-test.cfg` (generated): launch configs pointing at `build/ds1` with `GameType=darksun`, `DebugMode=4`, and `GUIScriptsPath=build/gui`. GemRB loads `<GUIScriptsPath>/GUIScripts/Main.py` and appends `GUIScripts/<GameType>` to `sys.path` (GUIScript.cpp Init), so a per-build copy of GemRB's root modules plus `darksun/` is enough, and the GemRB folder stays untouched (two worktrees can build at once). `DSHarness.py` finds its scenario at `../../../harness/current` from there.
- The player cfg (not the test cfg) writes `GUIEnhancements=31`: GemRB's default 23 (bits 1 empty-container outlines, 2 identify on transfer, 4 open container items, 16 mark scrolls) plus 8, with which `SDL20Video.cpp` calls `DisableGameControl` on `SDL_WINDOWEVENT_LEAVE` (sets `View::IgnoreEvents` on the game control, skipped in cutscenes) and undoes it on `ENTER`, so the area view stops edge-scrolling while the pointer is outside the window. The engine reads the cfg key into `config.GUIEnhancements`; `unhardcoded/shared/defaults.ini`'s 63 only seeds the GUIScript variable. The test cfg leaves it out because `harness.py` posts mouse messages to the window while the real pointer may be elsewhere, and an ignoring game control would drop them.
- [GemRB reference](/reference/gemrb-reference.md): GemRB 0.9.5 facts the type depends on (custom GameType lookup, DLG evaluation order, RandomNum behaviour).
- Related engine behavior: [Dialog continue window](/engine/dialog-continue-window.md), [Esc guard](/engine/esc-guard.md), [GemRB script execution](/engine/gemrb-script-execution.md).
