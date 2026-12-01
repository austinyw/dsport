---
type: task
title: 'Find out whether GemRB can scale the GUI'
description: 'Research: can stock GemRB draw the GUI (CHU windows, fonts, cursor) larger than its pixel size, separately from the area view, so a high-resolution game screen does not make the interface tiny?'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [.okf/reference/gemrb-reference.md]
tags: [display, research]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T01:00:00Z
---

# Find out whether GemRB can scale the GUI

## Goal
Know which ways stock GemRB offers to make the interface readable on a large screen, so the installer can pick a good default `Width`/`Height` from the user's desktop resolution (user idea, 2026-11-28).

Result: no GUI-only scale exists; SDL stretches the whole logical screen, and GemRB has an EE-style wheel zoom (25%..155%) for the area. Default = moderate logical height with the desktop aspect: [installer-resolution-default](/tasks/installer-resolution-default.md).

## Context
- The cfg's `Width`/`Height` set GemRB's logical game screen; in fullscreen SDL2 scales that screen to the desktop height (SDL_WINDOW_FULLSCREEN_DESKTOP, see [GemRB reference](/reference/gemrb-reference.md) "Fullscreen"). The GUI is drawn at its pixel size within it, so at the desktop's native 5120x1440 the windows would be tiny.
- A first grep found no GUI-only scale option in `D:\Downloads\gemrb\gemrb-wt\ship` (only `ScaleQuality`, an SDL render hint) and nothing in `doc/en/gemrb_ini.txt`: confirm properly.
- [Never modify GemRB](/project/working-rules.md): only cfg/ini options, 2DA tables and GUIScripts count.
- Feeds [widescreen](/tasks/widescreen.md) and [ultrawide](/tasks/ultrawide.md).

## Approach
1. Search GemRB's cfg keys (`Interface.cpp` config loading, `doc/en`), gem-*.ini flags, the GUIScript API (window/font/control scale, `SetSize` on windows) and the web docs/forum for GUI or HiDPI scaling.
2. Check what the EE-style GUIScripts in `D:\Downloads\gemrb\gemrb-wt\ship\gemrb\GUIScripts` do on big screens (centring only, or bigger CHU sets).
3. Write down the options and their cost. Without a native one, the fallback is the current approach: a logical screen with the desktop's aspect ratio and a moderate height (e.g. 768 or 1080), enlarged by SDL in fullscreen; the installer computes it from the detected desktop resolution.

## Done when
The findings are in the GemRB reference, and a follow-up task exists for the installer default (detect the desktop resolution, write `Width`/`Height`/`Fullscreen`) with the chosen method.

## Depends on
- Nothing.
