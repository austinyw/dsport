---
type: task
title: 'Installer picks Width/Height from the desktop resolution'
description: 'install.py detects the desktop resolution and writes a cfg Width/Height with the desktop aspect ratio and a moderate height, so SDL enlarges GUI and area together in fullscreen.'
status: draft
task_state: open
priority: 4
size: S
depends_on: [/tasks/widescreen.md]
touches: [tools/install.py, tools/build_game.py]
tags: [display, installer]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T12:00:00Z
---

# Installer picks Width/Height from the desktop resolution

## Goal
A fresh install starts at a resolution that fills the user's screen without making the interface tiny.

## Context
- [ui-scaling-research](/tasks/ui-scaling-research.md) found no GUI-only scale in stock GemRB; the only scale is SDL's stretch of the whole logical screen (see [GemRB reference](/reference/gemrb-reference.md) "GUI scaling", "Area zoom"). So the logical height decides how big the GUI looks, and the wheel zoom gives back map space.
- `tools/build_game.py` `write_cfgs()` writes `Width=1024 Height=768 Fullscreen=0` now.
- Needs non-4:3 widths to work first: [widescreen](/tasks/widescreen.md) (and [ultrawide](/tasks/ultrawide.md) for 21:9 and wider, e.g. 5120x1440).

## Approach
1. Detect the primary desktop size on Windows (ctypes: `SetProcessDPIAware` then `GetSystemMetrics(0/1)`), with a fallback to 1024x768.
2. Height = 768 (or the desktop height if smaller); Width = Height x desktop aspect, rounded to even, capped at what the GUIScripts support.
3. Write them through `write_cfgs()`; keep `Fullscreen` as it is unless the user decides otherwise.

## Done when
The installer writes the computed size, a test covers the computation for 1920x1080, 2560x1440 and 5120x1440, and the game starts at that size.

## Depends on
- [widescreen](/tasks/widescreen.md).
