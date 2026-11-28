---
type: architecture
title: "Dialog continue window"
description: "DSDialogUI re-anchors the continue/end window to the bottom of the message window on every open."
status: draft
tags: [dialog, ui, guiscripts]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-3f8fc60839623bd540c175062f83baf27e7c63e2
    resource: git:3f8fc60839623bd540c175062f83baf27e7c63e2
    last_modified: 2026-11-23T18:43:43Z
---

# Dialog continue window

`GUIWORLD.OpenDialogButton` placed the continue window once, from the message window's pre-dialog frame; at 1024x768 the window sat at y=768, off screen, and the dialog looked stuck. `gemrb/GUIScripts/darksun/DSDialogUI.py` wraps `OpenContinueMessageWindow` and `OpenEndMessageWindow` (which the core looks up by name on each use) so `_place()` sets the position from the MSGWIN frame before the original runs. `Game.EnterGame` installs it ([GemRB custom GameType](/engine/gemrb-custom-gametype.md)). This fixed the earlier prisoner-dialog bug.

## Button label
The stock `OpenContinueMessageWindow`/`OpenEndMessageWindow` label the button with strrefs 9372/9371 (66/67 only when the game type is the GemRB demo). Those were empty TLK padding entries, so the button had no label. `build_game.py` now writes the demo's texts into them (9371 = 67 "End dialog", 9372 = 66 "Continue"): a data fix, no script change. Shown by `click_look`'s `statue_look` and `statue_end` shots.
