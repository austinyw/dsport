---
type: task
title: 'Inventory: the paper sheet behind the paper doll'
description: 'DS2 draws its inventory figure on a parchment sheet (captures 011-015); try the paper pieces behind the darksun inventory window paper doll in both games.'
status: draft
task_state: done
parent: note-window-paper-frame
priority: 7
size: S
touches: [gemrb/GUIScripts/darksun/GUIINV.py, tools/dialogui.py, tests/scenarios]
tags: [ui, art]
verify: [inventory_paper_sheet, ds2_inventory_paper_sheet]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

**Opened (agent, 2026-12-12):** follow-up of [note-window-paper-frame](/tasks/note-window-paper-frame.md).

## Goal
In DS2's inventory the figure stands on a cream paper sheet (captures 011-015 in [DS2 screen captures](/reference/ds2-captures.md), "Window frames"). Put a sheet assembled from the DSPAP pieces behind the port's inventory paper doll, if it reads well over the stone.

## Do
- Find the paper doll's area in the darksun GUIINV window; write a sheet of that size (`dialogui.assemble`) in Stage A, both games.
- Shots before/after in both games for the user to judge.

## Justification
Listed by the user's 2026-12-04 preference as one of the three paper uses in DS2.

**Result (2026-12-17):** done, for the user to judge by eye. `dialogui.frames` writes `DSINVPAP` (Stage A, both games), a 188x199 sheet from the DSPAP pieces the size of the dark square the demo window draws round the paper doll; darksun `GUIINV.SetPaperSheet` grows the paper doll button (control 50) to that square, sets the sheet as its background and moves the button to the back of the window, since `CreateButton` puts the legs slot at the back and the grown sheet hid it (seen in the first after shot). Proved: `inventory_paper_sheet` and `ds2_inventory_paper_sheet` FAIL on main's game (no `GUIINV.PAPER_BG`) and PASS on this build. Before and after shots for both games: `work/inventory-paper-sheet/` in the main checkout (DS1's sheet is pinker, its own DSPAP palette). The doll shows no PC figure in either game, before or after: follow-up [inventory-paper-doll-figure](/tasks/inventory-paper-doll-figure.md).

## Finish

### Finish refusal 1 (2026-12-17)

Reason: REFUSED receipt-stale ds1 REFUSED verify-missing inventory_paper_sheet inventory-paper-sheet: merge refused (nothing merged), the suite gate (finish-suite-gate): ds1: the suite receipt of 2026-12-17 21:07:24 is stale (the game, tests or harness changed since): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --gate inventory-paper-sheet` in the worktree (after its build), commit, then finish again verify: inventory_paper_sheet is in no receipt of ds1, ds2 (a scenario of an untouched game, or misspelt?)

Fixed (2026-12-18): rebuilt DS1 in the worktree and reran `harness.py --gate inventory-paper-sheet`: 20/20 PASS, `inventory_paper_sheet` among them (fresh `build/receipt-ds1.json`); the DS2 receipt already holds `ds2_inventory_paper_sheet` PASS.
