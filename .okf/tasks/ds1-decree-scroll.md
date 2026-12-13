---
type: task
title: 'DS1: the king decree on the rolled scroll'
description: 'Show the arena announcer decree (dialog S002F611, "Citizens of Draj! ... Let the games begin!") on DS1 rolled scroll art DSSCROL, as DS1 capture 005.'
status: draft
task_state: in-progress
parent: note-window-paper-frame
priority: 7
size: M
touches: [gemrb/GUIScripts/darksun/DSNote.py, gemrb/GUIScripts/darksun/DSDialogUI.py, tests/scenarios]
tags: [ui, art, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

**Opened (agent, 2026-12-12):** follow-up of [note-window-paper-frame](/tasks/note-window-paper-frame.md).

## Goal
DS1 has no note items (no GPL handler prints BOOK), but it shows King Tectuktitlay's decree on a rolled scroll with knobs (DS1 capture 005; BMP 17000 = DSSCROL, written by `dialogui.frames` in both games). The port plays it as the plain dialog S002F611 in the stone dialog panel.

## Do
- Find what the GPL does to show the scroll (SHOW_PIC 17000? a PRINT mode string like DS2's BOOK) at GPL 2 around 0x0761.
- Show that dialog's decree lines on DSSCROL (DSNote's window with another background, or the dialog panel's background while that dialog runs).

## Justification
The user likes the paper/scroll frames for text (2026-12-04); this is DS1's one decree-style text.
