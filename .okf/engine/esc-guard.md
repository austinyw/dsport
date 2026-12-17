---
type: architecture
title: "Esc guard"
description: "DSEscGuard: a global Esc hotkey on GAMEWIN that prevents the engine assert after Esc."
status: draft
tags: [ui, crash, guiscripts]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-b46b2d5cb305b941a6084e5bb65e59fa6d906347
    resource: git:b46b2d5cb305b941a6084e5bb65e59fa6d906347
    last_modified: 2026-11-23T21:57:24Z
---

# Esc guard

**GemRB side:** bundle `D:/Downloads/gemrb/gemrb/.okf/subsystems/guiscript.md`, `D:/Downloads/gemrb/gemrb/.okf/subsystems/gui-views.md`; source `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/core/GUI/GameControl.cpp` ([map](/engine/index.md#gemrb-side-map)).

With no view consuming Esc, GAMEWIN hides and the next mouse event trips an engine assert (seen twice in play tests). `DSEscGuard.py` installs a zero-size escape button on GAMEWIN after GameControl exists; it cancels target mode when no top window is open and lets Esc reach an open top window. Installed from `Game.EnterGame` after the dialog UI ([GemRB custom GameType](/engine/gemrb-custom-gametype.md)). Esc needed real scancodes in `run_capture.ps1` because SDL ignored posted keys without them ([Play-test harness](/testing/play-test-harness.md)). An Esc pause/menu is an open task ([Esc pauses and opens a menu](/tasks/esc-pause-menu.md)).

## Pause menu (2026-11-26)
`_OnEsc`: with a target mode active, Esc only cancels it; otherwise it opens `DSPauseMenu` (or closes it when open: the modal menu does not disable GAMEWIN's hotkeys, so the guard also gets that Esc, and the menu's own escape button never does). The menu is the demo's GUIINV window 9 (text area + three BTNHOR buttons) moved so its 203-px COLORWIN background (drawn at the window's left edge of 278 px) is centred, modal (not shrunk with `SetSize`: a GemRB window is a ScrollView, and shrinking it below its controls' extent, here the 231-px CHU text area, scrolls every control left; see [gemrb-window-setsize-control-offset](/tasks/gemrb-window-setsize-control-offset.md)) with a grey shadow: "Return to game", "Quit to main menu" (QuitGame + Start), "Exit game". It pauses quietly (`GamePause(1, 3)`) and unpauses on close only if it paused. The CHU text area draws from the window's left edge whatever its frame, so the title is a created label (font NORMAL). Scenario `esc_menu` (harness `key` step). Not yet tested: the two quit buttons (no UI-click step in the harness).

**Save name window** (task pause-menu-save-name, 2026-12-03): Save game opens `dssave.chu` window 0 (alias `DSSAVENAME`, made by `tools/savenameui.py`, background `dssavwin.png`) modal over the menu, because GUIScripts cannot create a TextEdit (`GemRB.CreateView` has no edit control): a TextEdit (control 30) filled with "Save N" (the first unused N), a hint label (`New save` / `Overwrites that save` / `Type a name`, Save disabled while empty), Cancel (0) and Save (1). Save writes into the slot of the save already called that name (`GemRB.SaveGame(<that save>, name, ...)`, as GUISAVE overwrites), else a new one, closes the name window and shows "Saved: <name>" in the menu. The guard's Esc closes only the name window while it is open (`DSPauseMenu.IsNaming`). Shown by `pause_save_name` (types a name, overwrites it, Cancel, loads it from the start menu). Typing letters into the field does not reach GAMEWIN's hotkeys (the name window has the key focus). Pitfall: a Cancel click posted 800 ms after Save game (just after an overwrite save) was lost twice in a row and passed once a screenshot step delayed it; the cause was the driver's held click (SDL's garbage leave motion came before the button-up), fixed by posting press clicks with no hold; the wait is 800 ms again (task [harness-lost-click-after-save](/tasks/harness-lost-click-after-save.md)).

**Options panel** (task options-menu-ds-panel, 2026-12-10): Options hides the menu window and opens `dsopts.chu` window 0 (alias `DSOPTS`, `DSOptionsPanel.py`; CHU by `tools/optionsui.py`, background `dsoptwin.png` built in Stage A from the dialog panel's stone, both games): six rows (name label `0x10000010+row`, value button `row`), a caption strip (`0x10000001`) and Back (button 20). Rows 0/1 are display mode and interface scale (`DSOptions`); row 2 difficulty (each change plays the original's sound for the level, `DSOptions.DIFFICULTY_SOUNDS`: DS1 BVOC 79/76/75/9, DS2 205/143/231/24 for Easy..Hideous, Story = Easy's; task difficulty-voice-cues, scenarios `difficulty_sounds`, `ds2_difficulty_sounds`); rows 3/4 Sound volume and Music volume (task options-sound-volume-rows: `DSOptions.NextVolume` steps `Volume SFX` / `Volume Music` through 0/25/50/75/100, stored as cfg keys like the difficulty; SFX applies at once because `AudioSettings` reads it per sound, music needs `GemRB.UpdateVolume(1)`; the Sound row also sets `Volume Ambients` and `Volume Voices` and calls `GemRB.UpdateVolume(2)`, task options-sound-row-ambients); row 5 the key list. `_OnEsc` closes the panel first (back to the menu), as with the save-name window.

## Store window (task store-selection-reset, 2026-12-01)
The store window (`DSStore`) is not a top window made by `CreateTopWinLoader`, so GAMEWIN stays enabled under it and the guard gets Esc before the store's Done button (`MakeEscape`): the pause menu opened over the store. `_OnEsc` now closes an open store first (`sys.modules["GUISTORE"].CloseStoreWindow`). The same holds for any window we open ourselves over the game without disabling GAMEWIN: handle it in the guard. Shown by `store_window` (Esc closes the store, no pause menu). A window shown modal over the store (the item description, `ShowModal`) does not get Esc either, for the same reason: the guard asks `DSStore.CloseInfo()` first, so Esc closes the description and leaves the store open (store-item-info).
