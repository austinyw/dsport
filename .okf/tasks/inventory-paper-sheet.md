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

**Result (2026-12-17):** done, for the user to judge by eye. `dialogui.frames` writes `DSINVPAP` (Stage A, both games), a 188x199 sheet from the DSPAP pieces the size of the dark square the demo window draws round the paper doll; darksun `GUIINV.SetPaperSheet` grows the paper doll button (control 50) to that square, sets the sheet as its background and moves the button to the back of the window, since `CreateButton` puts the legs slot at the back and the grown sheet hid it (seen in the first after shot). Proved: `inventory_paper_sheet` and `ds2_inventory_paper_sheet` FAIL on main's game (no `GUIINV.PAPER_BG`) and PASS on this build. What the player sees is observed on the shot (`shot_pixels`, verifier fail 1): the sheet's cream inside PAPER_FRAME's screen rect [545, 71, 188, 199] (>= 10000 px; 0 on main, ~18000 / ~17000 after in DS1 / DS2), and the legs slot's black icon in [624, 205, 36, 35] (>= 150 px; ~235 after; FAILS with the `Window.AddSubview (Button)` line removed, checked by hand). Before and after shots for both games: `work/inventory-paper-sheet/` in the main checkout (DS1's sheet is pinker, its own DSPAP palette). The doll shows no PC figure in either game, before or after: follow-up [inventory-paper-doll-figure](/tasks/inventory-paper-doll-figure.md).

## Finish

### Finish refusal 1 (2026-12-17)

Reason: REFUSED receipt-stale ds1 REFUSED verify-missing inventory_paper_sheet inventory-paper-sheet: merge refused (nothing merged), the suite gate (finish-suite-gate): ds1: the suite receipt of 2026-12-17 21:07:24 is stale (the game, tests or harness changed since): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --gate inventory-paper-sheet` in the worktree (after its build), commit, then finish again verify: inventory_paper_sheet is in no receipt of ds1, ds2 (a scenario of an untouched game, or misspelt?)

Fixed (2026-12-18): rebuilt DS1 in the worktree and reran `harness.py --gate inventory-paper-sheet`: 20/20 PASS, `inventory_paper_sheet` among them (fresh `build/receipt-ds1.json`); the DS2 receipt already holds `ds2_inventory_paper_sheet` PASS.

## Verifier

### Verifier fail 1 (2026-12-18)

Reasons: The visible result is not observed by either scenario. inventory_paper_sheet and ds2_inventory_paper_sheet assert only that DSINVPAP exists, that the global GUIINV.PaperSheet (set in code whether or not SetBackground worked) equals PAPER_BG, and that control 50's frame equals PAPER_FRAME. So they would still pass if the sheet were not drawn, or if the `Window.AddSubview(Button)` z-order fix were removed and the grown sheet covered the legs slot again (the bug the author saw in the first after shot). Fix: add `shot_pixels` expects after the "shot" step in both scenarios (the harness supports them: tools/harness.py:533, example in tests/scenarios/dialog_spoken_reply_dim.json). One should count the sheet's cream colour inside PAPER_FRAME, so it fails on main. Another should count a colour of the legs slot's own art inside its rect, so it fails if the paper doll is drawn over it. Then rerun the gate for DS1 and DS2 and the prove runs, and commit.

- check-done-when: pass - I reran `harness.py --gate inventory-paper-sheet` on the DS1 build, which matches the commit: 20/20 passed in 153s, `inventory_paper_sheet` PASS, and it wrote a fresh build/receipt-ds1.json, so the earlier STALE and 'in no receipt' gate lines no longer apply. `harness.py --ds2 ds2_inventory_paper_sheet` also PASSED. In both of my shots a cream DSINVPAP sheet sits behind the paper doll, in the dark square between the equipment slots.
- check-scenarios: pass - Both new scenarios open the inventory through `GUIINV.OpenInventoryWindow()`, the same GUI handler the inventory button calls, not a raw engine `do` or a test helper. Their asserts read state the change itself sets (the control 50 frame, `GUIINV.PaperSheet`), not values the scenario wrote.
- check-behavior: fail - Players now see a cream paper sheet behind the inventory paper doll, with the legs slot still visible in front of it; my shots show both. But neither scenario checks anything on screen. They assert only `HasResource`, the global `PaperSheet` (set in code right after `SetBackground` succeeds or fails) and the button frame, so both would still pass if the background failed to draw or if the `Window.AddSubview(Button)` reordering were removed and the sheet hid the legs slot. The harness already supports a `shot_pixels` expect (tools/harness.py:533, used in dialog_spoken_reply_dim.json) that could check both.
- check-loosened: pass - `git diff main...HEAD -- tests/` adds only two new scenario files and edits no existing scenario, and `receipt.py --loosened` found nothing.
- check-todo-delta: n/a - The diff changes the GUIINV.py GUI script and the dialogui.py art tool, not a ds1_*/ds2_* translator or script patches.
- check-followups: pass - The one task filed, inventory-paper-doll-figure, covers the PC figure that is missing on main too (before and after). It is not part of this task's paper-sheet goal.
Fixed (2026-12-18): both scenarios now end with two `shot_pixels` expects on the shot: the cream sheet in PAPER_FRAME (fails on main, now in `base_fails`) and the legs slot's black icon (fails with the z-order line removed). `--prove` OK for both; `harness.py --gate inventory-paper-sheet` 20/20 PASS (DS1) and 14/14 PASS (DS2).

### Finish refusal 2 (2026-12-18)

Reason: REFUSED receipt-stale ds1 REFUSED verify-missing inventory_paper_sheet inventory-paper-sheet: merge refused (nothing merged), the suite gate (finish-suite-gate): ds1: the suite receipt of 2026-12-18 01:33:02 is stale (the game, tests or harness changed since): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --gate inventory-paper-sheet` in the worktree (after its build), commit, then finish again verify: inventory_paper_sheet is in no receipt of ds1, ds2 (a scenario of an untouched game, or misspelt?)

Fixed (2026-12-18): cause was main's newer receipt/buildstamp tools computing a different key than the branch's. Merged main into the branch (0566a4af), rebuilt DS1 and DS2, reran `harness.py --gate inventory-paper-sheet` (DS1 PASS, `inventory_paper_sheet` among them) and `--ds2` (13/13 PASS), and `--prove` both scenarios (main FAIL, this build PASS). Main's `receipt.check` on HEAD now returns no refusals.
