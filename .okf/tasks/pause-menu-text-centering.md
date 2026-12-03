---
type: task
title: 'Centre the pause menu''s label and button texts'
description: 'DSPauseMenu texts sit ~30 px left of their controls'' centres (likely DSFONT drawn at 2x but measured at 1x).'
status: draft
task_state: open
priority: 3
size: S
touches: [gemrb/GUIScripts/darksun/DSPauseMenu.py]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T05:00:00Z
sources:
  - id: pause-menu-save-quit
    resource: /tasks/pause-menu-save-quit.md
    title: 'Save game and quit to menu from the pause menu'
---

# Centre the pause menu's label and button texts

## Goal
In the `esc_menu` and `pause_save_quit` shots, "Game paused" / "Saved: Save 1" (a centred label at x 20..183 in the 203 px window) and the button texts ("Resume", "Save game", "Quit") are drawn ~30 px left of their control's centre. "Saved: Save 1" starts at the window's left edge. The likely cause is that the Dark Sun font is drawn at 2x but measured at 1x for alignment. Find the cause, then centre the texts. If the cause is in how the font is set up, fix it there and not in DSPauseMenu.

## Context
- [pause-menu-save-quit](/tasks/pause-menu-save-quit.md) found this. It was already there before that change (the old "Game paused" label shows the same offset).

## Done when
The `esc_menu` and `pause_save_quit` shots show the label and button texts centred.
