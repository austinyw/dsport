---
type: task
title: 'Store never opens in manual play: End dialog button hidden under the dialog panel'
description: 'User report from the ultrawide check: Jark answers "Please browse..." and then there is no button to end the page, so the store never opens. The dialog panel was drawn over the End dialog button at every screen size.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSDialogUI.py, gemrb/GUIScripts/darksun/DSHarness.py, tools/harness.py, tests/scenarios/store_window.json, .okf/engine/dialog-continue-window.md, .okf/testing/scenario-format.md, .okf/tasks/ultrawide.md, .okf/tasks/harness-manual-mode.md]
tags: [dialog, ui, store, harness]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-01T16:00:00Z
---

# Store never opens in manual play: End dialog button hidden under the dialog panel

## Goal
A dialog that ends on a text page after a reply (Jark's "Please browse and tell me what you want to purchase.") shows its "End dialog" button, so the player can close it and the store opens.

**Result (2026-12-01):** fixed in `DSDialogUI` (`_front` focuses the continue window after the stock `OpenEndMessageWindow`, which, unlike `OpenContinueMessageWindow`, does not). Not an ultrawide bug: the same at 1280x720. Details in [Dialog continue window](/engine/dialog-continue-window.md).

## Context
- User's manual check at 5120x1440 (2026-12-01, [ultrawide](/tasks/ultrawide.md)): "he did answer please browse, but then there was no continue button, and clicking elsewhere didn't move past it."
- Why no scenario caught it: the `continue` step calls the dialog handler, and even a real click at the button's place works while the panel covers it. Only the picture is wrong.
- New harness steps: `{"continue": "mouse"}` (a real click on the button) and `{"continue_shown": "<shot>"}` (the driver compares a shot with the button and one with its window moved off screen; `tools/harness.py shots_differ`). `Button.SetVisible(False)` leaves the old picture on screen, so the check moves the window instead.

- Follow-ups filed: [missing-animation-chmb1](/tasks/missing-animation-chmb1.md) (26,940 animation errors in the user's log); a note in [harness-manual-mode](/tasks/harness-manual-mode.md) on why the manual test was hard to reach.

## Done when
`store_window` fails without the fix and passes with it (checked both ways, also at `--res 5120x1440`); all scenarios pass.
