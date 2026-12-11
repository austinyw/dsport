---
type: task
title: 'Portrait column hides the right 86 px of every area'
description: 'The 150 px portrait column overlays GameControl, but the view only scrolls 64 px past an area edge, so exits and creatures at an area east edge sit under the column (D2RG01 Exit0: 10 of its 94 px are clickable).'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
parent: suite-fix-dummy-input-keys
touches: [gemrb/GUIScripts/darksun/DSPortraitColumn.py, gemrb/GUIScripts/darksun/DSHarness.py, gemrb/override/keymap.ini, gemrb/override/keymap.2da, tools/harness.py, tests/scenarios]
verify: [ds2_portrait_column_hide, ds2_exit_d2rg01, ds2_ui_portrait_column, ui_portrait_column, walk_jog_toggle]
tags: [ui, portrait-column, ds1, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# Portrait column hides the right edge of areas

## Goal
A player can see and click everything up to an area's east edge while the portrait column is open.

## Context
- Found by suite-fix-dummy-input-keys (2026-12-10): `ds2_exit_d2rg01` clicked Exit0 at area x 6090 and the press went to portrait PC 4 (`[DSPortraitColumn] press PC 4` in run.log). The scenario's runs failed from the first one after 3c0779da (ui-portrait-column) and passed before it.
- The numbers: `GameControl::MoveViewportTo` (0.9.5, `core/GUI/GameControl.cpp`) clamps the view origin to `mapsize.w - viewport.w + 64`, so the area's east edge is drawn at screen x `w - 64`. The column (`DSPortraitColumn.Open`) covers `w - 150 .. w`, so the last 86 area px are under it at any resolution. D2RG01 (6144 wide) Exit0 is x 6048-6141, and only 6048-6057 is visible. The scenario now clicks x 6052.
- The bottom edge has the same issue with the 230 px bottom panel, unless the message-window offset in `MoveViewportTo` already covers it (check).

## Why it matters
The overlay makes edge exits nearly impossible to click (D2RG01's road to Tyr), and the same goes for any edge exit in DS1 or DS2.

## Approach (needs the user's choice)
- (a) Shrink GameControl's frame by `COL_W` while the column is open, so the view clamps to the visible width. The map then stops at the column (BG2 look).
- (b) Keep the overlay and give the column a hide toggle.
- (c) Accept it, and move edge exits inward in conversion.

## Findings (worker, 2026-12-10)
- **(a) cannot be done in GUIScript on 0.9.5 / `ship`.** `GameControl::viewport` takes its size only in the constructor (`GameControl.cpp:116`, `viewport(Point{0,0}, frame.size)`) and in `ScaleViewport` (zoom). GameControl has no `SizeChanged` override, so a smaller GameControl frame still clamps with the full screen width: the map would only be clipped earlier and the hidden strip would grow by the clamp, not shrink. `MoveViewportTo` (`GameControl.cpp:1740-1802`) hard-codes the 64 px east overflow and has no GUIScript entry point (no `MoveViewport` in `plugins/GUIScript`), so Python cannot pan further either.
- (a) therefore needs an engine change (GameControl resizes `viewport` in `SizeChanged`, or the overflow becomes configurable). It reaches players only in a GemRB release (we never ship our own GemRB). Filed as the proposed task `upstream-gamecontrol-viewport-follows-frame`.
- Bottom edge: `MoveViewportTo` lets the view go `mwinh + 50` px past the south edge, where `mwinh` is the height of the message TextArea's window (`core->GetMessageTextArea()->GetWindow()`). Whether that covers the 230 px bottom panel depends on the MSGWIN height in the finished bottom panel (the action bar is a separate window, not counted). Not measured: it can be checked once the bottom-panel layout is settled.
- No code changed.

## Open questions for the user
1. Which way: (a) via the upstream engine change (players get it with a later GemRB release; until then the edge stays hidden), (b) a hide toggle for the column in Python now, (c) move edge exits inward in conversion, or a mix (for example (b) now and (a) upstream)?
2. If (b): which key or button toggles the column?

## Decision (user, 2026-12-10)
- **(b) only**: a hide/show toggle for the portrait column in Python. No upstream engine change, no moving of exits.
- The toggle is both a **hotkey** and a **button** on the column. Pick a key that no BG2 hotkey or DS key in `gemrb/GUIScripts/darksun` already uses, and record it in the task file.
- So `upstream-gamecontrol-viewport-follows-frame` is not needed for this task (it may stay proposed or be rejected; the user did not ask for it).

## Result (worker, 2026-12-11)
Result: done. The column hides and shows by the **V** key and by two buttons; `ds2_exit_d2rg01` hides it by V and clicks Exit0's centre (x 6094); the new `ds2_portrait_column_hide` hides it by V, clicks D2RG01 x 6120 (screen x 1192 of 1280, under where the column was), reaches D2RG32, then shows it by the tab, hides it by the column's button and shows it by the tab (real clicks).
- **Key: V.** BG2's `Keymap.ini` (GOG install) binds I R G J M W P O C H U T X Q A Y Z, F1-F12, 0-9, `-`, `+`, Tab, Space; GameControl's own plain keys are 0-9, Tab, Esc and the arrows (its letters are Ctrl cheat keys); DS binds R (walk/jog) and I (inventory window). V is free. It goes through `keymap.ini`/`keymap.2da` (as R does), not a global button hotkey: a keymap key runs only from GameControl, so typing V in a save name does not toggle the column.
- **Buttons:** `>` (PORTWIN control 90, on the column's right rim, top) hides; `<` on the 24 px `PORTTAB` window at the screen's top-right corner shows. The tab cannot sit over the column while it shows: the column's `Focus()` (and any click on a portrait) raises the column's window over it, which ate the first tab press. So the tab is off screen while the column shows.
- **Hidden = off screen** (frame x = screen width), not invisible: `Interface::ToggleViewsVisible(…, "HIDE_CUT")` clears every HIDE_CUT window's Invisible flag after a cutscene, and the 1-6 portrait hotkeys still work.
- Harness: `v` added to `tools/harness.py` KEYS and `DSHarness._SDL_KEYS` (the dummy-video path).
- **Flake at x 6120 (not the column):** with object 3508's encounter loop on, the travel after Yes failed 2 of 4 parallel runs: each failing run loaded `s045d078.dlg` and dropped the reply's actions (the `ds2-exit-walk-in` race, evidence added there). So the new scenario sets `pre_globals` `PN3508_1 = 9` (4/4 travel under `-j4`); `ds2_exit_d2rg01` keeps the loop on as before (it failed 1 of 9 runs that way at x 6094, passed 4/4 alone under `-j4`).
- Runs (DS2, dummy video): `ds2_portrait_column_hide` 4/4 under `-j4`; `ds2_exit_d2rg01` 4/4 under `-j4`; `ds2_ui_portrait_column` pass.

## Done when
The column hides and shows by its hotkey and by its button. With it hidden, a scenario clicks D2RG01 Exit0 at x 6120 and reaches D2RG32, and `ds2_exit_d2rg01` can go back to its centre click (hiding the column first).
