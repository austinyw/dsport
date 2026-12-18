---
type: architecture
title: "Movement run mode"
description: "The game starts in Always Run (jog); GOXY maps to MoveToPoint."
status: draft
tags: [movement, run, ui]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-841ddc15a907cf6cb32c00f4fc173ba775c5c456
    resource: git:841ddc15a907cf6cb32c00f4fc173ba775c5c456
    last_modified: 2026-11-24T04:15:17Z
---

# Movement run mode

Walking is too slow in this game ([idea](/ideas/jog-by-default.md)), so `Game.EnterGame` turns Always Run on. GemRB 0.9.5 creates the GameControl (`Interface::LoadGame` -> `StartGameControl`) before it calls `Game.EnterGame`, and the constructor copies the `Always Run` var into its own flag; a `SetVar` in EnterGame therefore only changed the var, and the game actually walked (2026-12-01, found by walk-jog-toggle). EnterGame now calls `GemRB.GameControlToggleAlwaysRun()` when the var is 0, which sets both. Every game entry (new or loaded) starts jogging. GemRB's run mode needs `RunToPoint` in `action.ids` or it logs an invalid action ([GemRB id tables](/engine/gemrb-id-tables.md)). GOXY translates to `MoveToPoint` ([GPL script translation](/translation/gpl-script-translation.md)). The R key toggles walk/jog ([Walk/jog toggle](/tasks/walk-jog-toggle.md), 2026-12-01): GemRB's own KeyMap reads `override/keymap.ini` (`Toggle Always Run = r`; only single characters, F-keys/tab/space are reserved) and `override/keymap.2da` (our copy replaces `unhardcoded/shared/keymap.2da`, so it lists only `Toggle_Always_Run -> Game.ToggleAlwaysRun`), which calls `GemRB.GameControlToggleAlwaysRun()`. KeyMap is consulted only by GameControl, so the key works while the area view has the keyboard, not inside open windows. Keys go to the front window that does not ignore events (`WindowManager::GetFocusWindow`), so any always-open in-game window created after GAMEWIN (the portrait column, `DSPortraitColumn.Open`) must set `win.SetEventProxy(GUICommon.GameControl)`, as stock `Container.py` does: `Window::OnKeyPress` then hands the keys it does not handle to GameControl. Without it R stopped working (baseline-regression-2026-12-10-2, after ui-portrait-column). Scenario: `walk_jog_toggle`. The menu column's run button (task walk-jog-button) calls the same `Game.ToggleAlwaysRun`, so it works while a window has the keyboard; it is labelled JOG or WALK, and every toggle (key or button) adds Jogging or Walking to the message log. Scenario: `walk_jog_button`.
