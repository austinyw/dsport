---
type: task
title: 'Test runs must not open windows or flash the screen'
description: 'User report 2026-12-01: since the fullscreen/widescreen work, test runs opened windows and flashed the screen going fullscreen. Find the leak and stop it.'
status: draft
task_state: done
priority: 1
size: S
touches: [tools/harness.py, tools/gemrb_fullscreen_probe.py, tools/run_capture.ps1, tools/visible_watch.py, tools/buildstamp.py, .okf/testing/play-test-harness.md]
tags: [harness, workflow]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
---

# Test runs must not open windows or flash the screen

## Goal
User report (2026-12-01): test runs open windows and flash the screen "while moving to full screen" instead of staying in the background.

Result (2026-12-02): hidden runs leak nothing. The flashes came from visible-desktop runs (`gemrb_fullscreen_probe.py --fg`). Claude sessions are now refused every visible launch unless `DSPORT_VISIBLE=1` is set. 83/83 scenarios pass.

## What was measured
I wrote a watcher, now `tools/visible_watch.py <seconds>`, that polls the visible desktop every 10 ms. It logs gemrb.exe windows, any newly visible top-level window, foreground changes and the display mode. Results:
- `harness.py fullscreen_toggle` (9 real `SetFullScreen` toggles) and `harness.py widescreen`: no window, no display-mode change. Both PASS.
- `gemrb_fullscreen_probe.py D:/Downloads/gemrb 800x600 2` (default: hidden desktop `dsfsprobe`, real Ctrl+F): nothing leaked either.
- The harness itself still always launches on the private desktop. No scenario or tool passes `--foreground`.

## Cause
The flashes came from GemRB runs on the visible desktop. The upstream-fullscreen-window-size session ran `gemrb_fullscreen_probe.py --fg` on 2026-12-01 (its notes say "hidden and visible desktop give the same numbers"). That is real fullscreen switching on the user's screen, on the day of the report. `harness.py --foreground/--keep-open` and `tools/run_capture.ps1` are the other visible launchers.

## Fix
`harness.visible_allowed()` refuses a visible launch when `CLAUDECODE=1` unless `DSPORT_VISIBLE=1` is set (set it only when the user asks for a visible run). It covers `harness.py --foreground/--keep-open` and `gemrb_fullscreen_probe.py --fg`, and `run_capture.ps1` has the same check. All three were checked to refuse with exit 2 in a Claude shell. The user's own shells (no `CLAUDECODE`) are not affected. Recorded in [play-test harness](/testing/play-test-harness.md), "Window handling".

If the user still sees flashes after this, run the watcher during the suspect run. Anything that shows up on the visible desktop points to the tool that leaks.
