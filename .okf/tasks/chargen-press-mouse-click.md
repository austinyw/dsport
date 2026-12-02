---
type: task
title: 'Menu press steps also check the button frame (mouse click)'
description: 'The menu "press" step fires a button through an F12 window hotkey, so a wrong CHU frame (button off-screen, covered, zero-size) still passes; try a real posted mouse click now that the MenuTick stall is fixed.'
status: draft
task_state: done
priority: 3
size: M
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tools/harness.py, .okf/testing/scenario-format.md, tests/scenarios/chargen_clicks.json]
tags: [testing, harness, chargen]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T06:20:00Z
---

# Menu press steps also check the button frame (mouse click)

## Goal
A `press` (or a new `click` menu step) reaches the button through GemRB's mouse hit test, so `chargen_clicks` also fails when a GUICG.CHU frame is wrong (button outside its window, covered by another control, zero size).

Result (2026-12-02, done): `press` now defaults to a real posted left click at the control's centre (window + CHU frame), followed by the F11 sentinel; `"mouse": false` (step) or `"press_mouse": false` (scenario) keeps the F12 hotkey path. The step fails when the frame lies outside its window, has zero size or its centre is off screen. Mouse presses may target a TextEdit: `chargen_clicks` now clicks the name field before typing (a click takes the key focus off it). `chargen_clicks` passed 5 runs in a row, the suite 90/90; with the portrait Done button moved to x=700 in `tools/chargenui.py` it fails at that press. Notes in [Play-test harness](/testing/play-test-harness.md).

## Context
Follow-up of [chargen-ui-press-coverage](/tasks/chargen-ui-press-coverage.md). That task first posted real mouse clicks (driver `click` at the control's centre, move/down/up back to back) and they seemed to get lost after about 7.5 s in the menus. The cause was not the mouse: `DSHarness.MenuTick` re-armed itself with `GemRB.SetTimer(..., 1)`, which fires twice, so the ticks doubled until GemRB ran one frame every few seconds ([Play-test harness](/testing/play-test-harness.md)). The press step was switched to an F12 window hotkey before that was found, and the mouse path was never retried with the fix.

Hidden-desktop mouse notes: SDL answers `WM_MOUSELEAVE` by moving its mouse to `GetCursorPos`, so `center_on_cursor` moves the window to put the click point on the hidden desktop's cursor; in a probe one posted move after a long idle landed at client (0,0).

## Approach
- Add a `mouse: true` option (or a `click` menu step) that emits the driver `click` with the control's centre (`win.GetFrame()` + `ctrl.GetFrame()`), keeping the existence/visibility/enabled checks.
- Sync it like `press`: wait for `driver.ack`, then check that the click arrived (e.g. the F11 sentinel posted after the click).
- Run `chargen_clicks` with mouse presses 5 times; if stable, make it the default for fixed buttons.

## Done when
`chargen_clicks` passes with mouse presses 5 runs in a row, and fails when a GUICG button frame is moved off its window (`tools/chargenui.py`).

## Depends on
- None
