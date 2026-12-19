---
type: task
title: 'Menus: drop the small triangle beside the option boxes'
description: 'Every DS2 menu option box has a little triangle next to it, which looks extra.'
status: draft
task_state: open
priority: 2
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/, tools/ui_art.py]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T04:00:00Z
---

# Menus: drop the small triangle beside the option boxes

**User report (2026-12-19, play-test of DS2 on Windows; may apply to DS1 too):**
"in DS2, all the menu things have a little triangle next to rectangle option boxes. seems extra"

## Do
- Find what draws the triangle: a button's own picture (the CHU/BAM the build writes from the original UI art), a separate control, or a text glyph. Compare with the original's menus (DOSBox captures in `E:/games/Dark Sun 2/capture/` and DS1's).
- If the original has no triangle there, remove it; if it has one, say where and why ours looks different.
- Check DS1's menus for the same.

## Done when
- A before/after screenshot of the start menu, the in-game menu and character creation in both games (headless capture via the harness, never a visible launch), in the Result.
- Related: [ds-menu-option-box-borders](/tasks/ds-menu-option-box-borders.md), [ds-menu-option-text-fit](/tasks/ds-menu-option-text-fit.md).
