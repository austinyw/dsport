---
type: task
title: 'No edge scrolling while the pointer is outside the window (GUIEnhancements bit 8)'
description: 'Write GUIEnhancements=31 (GemRB default 23 plus bit 8) in the game cfg, so the area view stops edge-scrolling when the pointer leaves the window.'
status: draft
task_state: needs-user
priority: 2
size: S
depends_on: []
touches: [tools/build_game.py]
tags: [display, input, cfg]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T05:30:00Z
---

# No edge scrolling while the pointer is outside the window

## Goal
In windowed mode, a pointer outside the window does not scroll the area view (half of the cursor problem in [upstream-fullscreen-cursor](/tasks/upstream-fullscreen-cursor.md), with no engine change).

**Result:** `write_cfgs` writes `GUIEnhancements=31` into the player cfg only (the test cfg is unchanged: the harness posts clicks while the real pointer may be outside the window; see [gemrb-custom-gametype](/engine/gemrb-custom-gametype.md)). Bits 1, 2, 4, 16 are GemRB's defaults. **Needs the user:** in a windowed game, move the pointer off the window past an edge and confirm the view no longer scrolls; then set `done`.

## Context
- GemRB `SDL20Video.cpp`: on `SDL_WINDOWEVENT_LEAVE`/`ENTER`, `GUIEnhancements & 8` disables/enables game control. Default `GUIEnhancements = 23` (`InterfaceConfig.h`) lacks bit 8; our cfg writes no key.
- Check what bits 1, 2, 4, 16 do before writing 31, and that disabling game control on leave has no side effect (e.g. a dialog or a held drag when the pointer leaves).
- Does not help fullscreen (the black bars are inside the window).

## Done when
`build_game.write_cfgs` writes `GUIEnhancements=31`, the suite passes, and the user confirms windowed toggling no longer scrolls away.
