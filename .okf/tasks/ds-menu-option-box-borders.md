---
type: task
title: 'Menus: option boxes miss their bottom and right borders'
description: 'The rectangular option boxes in the DS2 menus have no bottom or right border.'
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

# Menus: option boxes miss their bottom and right borders

**User report (2026-12-19, play-test of DS2 on Windows; may apply to DS1 too):**
"the option boxes don't have bottom or right borders"

## Do
- Likely a size mismatch: the button frame drawn one pixel (or one scale step) larger than its picture, or the picture cropped at its right/bottom edge when scaled. Measure the control's rect against its BAM frame size.
- Check DS1's option boxes too.

## Done when
- Screenshot pixels show all four borders on every option box of the start menu, in-game menu and character creation, both games (Result has crops at x3).
