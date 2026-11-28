---
type: task
title: 'Widescreen resolutions'
description: 'The game runs at 16:9 resolutions (1280x720, 1920x1080) with the Dark Sun GUI placed sensibly, not only at the 1024x768 the cfg uses now.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [gemrb/GUIScripts/darksun/, tools/build_game.py, tools/dialogui.py, tools/harness.py, tests/scenarios/widescreen.json]
tags: [display, gui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T16:30:00Z
---

# Widescreen resolutions

## Goal
Playing at 16:9 works: the area view fills the screen, and the GUI windows (dialog, inventory, store, menus) are placed and sized correctly, with nothing cut off.

Result: works at 1280x720 and 1920x1080. Only the dialog panel needed work (GemRB blits backgrounds unscaled): dialogui.py now builds DSP<w>/DSPD<w> panels for six widths and DSDialogUI picks the widest that fits, centred; every other window is WINDOW_CENTER already. Scenario `widescreen` (scenario `cfg` key, harness `--res WxH`) checks each window is on screen and takes screenshots. The cfg default stays 1024x768 (the user can choose a 16:9 default).

## Context
- `tools/build_game.py` `write_cfgs()` writes `Width=1024 Height=768`. GemRB positions CHU windows relative to the screen; see the GemRB docs (Width/Height) and how the bg2/iwd2 GUIScripts handle larger screens.
- Related: [dialog-window-look](/tasks/dialog-window-look.md).

## Approach
1. Add a harness option (or a scenario `cfg` override) to run at a given resolution; screenshot each window at 1280x720 and 1920x1080.
2. Fix window placement in the darksun GUIScripts (centre or anchor), and change the cfg default if 16:9 should be the default.

## Done when
Screenshot scenarios at 16:9 look right, and the full suite passes at the default resolution.

## Depends on
- Nothing.
