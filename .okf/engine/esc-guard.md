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

With no view consuming Esc, GAMEWIN hides and the next mouse event trips an engine assert (seen twice in play tests). `DSEscGuard.py` installs a zero-size escape button on GAMEWIN after GameControl exists; it cancels target mode when no top window is open and lets Esc reach an open top window. Installed from `Game.EnterGame` after the dialog UI ([GemRB custom GameType](/engine/gemrb-custom-gametype.md)). Esc needed real scancodes in `run_capture.ps1` because SDL ignored posted keys without them ([Play-test harness](/testing/play-test-harness.md)). An Esc pause/menu is an open task ([Esc pauses and opens a menu](/tasks/esc-pause-menu.md)).

## Pause menu (2026-11-26)
`_OnEsc`: with a target mode active, Esc only cancels it; otherwise it opens `DSPauseMenu` (or closes it when open: the modal menu does not disable GAMEWIN's hotkeys, so the guard also gets that Esc, and the menu's own escape button never does). The menu is the demo's GUIINV window 9 (text area + three BTNHOR buttons) moved so its 203-px COLORWIN background (drawn at the window's left edge of 278 px) is centred, modal (not shrunk with `SetSize`: a GemRB window is a ScrollView, and shrinking it below its controls' extent, here the 231-px CHU text area, scrolls every control left; see [gemrb-window-setsize-control-offset](/tasks/gemrb-window-setsize-control-offset.md)) with a grey shadow: "Return to game", "Quit to main menu" (QuitGame + Start), "Exit game". It pauses quietly (`GamePause(1, 3)`) and unpauses on close only if it paused. The CHU text area draws from the window's left edge whatever its frame, so the title is a created label (font NORMAL). Scenario `esc_menu` (harness `key` step). Not yet tested: the two quit buttons (no UI-click step in the harness).

## Store window (task store-selection-reset, 2026-12-01)
The store window (`DSStore`) is not a top window made by `CreateTopWinLoader`, so GAMEWIN stays enabled under it and the guard gets Esc before the store's Done button (`MakeEscape`): the pause menu opened over the store. `_OnEsc` now closes an open store first (`sys.modules["GUISTORE"].CloseStoreWindow`). The same holds for any window we open ourselves over the game without disabling GAMEWIN: handle it in the guard. Shown by `store_window` (Esc closes the store, no pause menu). A window shown modal over the store (the item description, `ShowModal`) does not get Esc either, for the same reason: the guard asks `DSStore.CloseInfo()` first, so Esc closes the description and leaves the store open (store-item-info).
