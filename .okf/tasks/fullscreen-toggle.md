---
type: task
title: 'Fullscreen and switching fullscreen/windowed'
description: 'The game runs fullscreen, and switching between fullscreen and windowed keeps the display, GUI and mouse working.'
status: draft
task_state: open
priority: 2
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/, tools/build_game.py]
tags: [display]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T16:30:00Z
---

# Fullscreen and switching fullscreen/windowed

## Goal
`Fullscreen=1` works at the desktop resolution (including ultrawide), and toggling at run time does not break rendering, window placement, mouse coordinates or the cursor, in the area view and with a dialog or menu open.

## Context
- The cfg writes `Fullscreen=0`. GemRB toggles fullscreen with a hotkey (check which, e.g. Alt+Enter) and possibly an options-menu control; check the darksun GUIScripts.
- Related: [widescreen](/tasks/widescreen.md), [ultrawide](/tasks/ultrawide.md).

## Approach
1. Try it by hand first: start fullscreen, toggle a few times in the area, in a dialog and in the inventory; note what breaks.
2. If GemRB's Python API can toggle fullscreen, add a harness scenario; otherwise write a manual checklist for the user.

## Done when
Starting fullscreen and repeated toggling work (user check on their monitor: `needs-user`).

## Depends on
- Nothing.
