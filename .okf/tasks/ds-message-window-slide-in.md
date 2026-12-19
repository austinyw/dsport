---
type: task
title: 'Bottom text window: text slides in from off-screen at the bottom left'
description: 'In DS1 and DS2 the text of the bottom (message) window slides in from off-screen at the bottom left instead of appearing in place.'
status: draft
task_state: open
priority: 2
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T05:00:00Z
---

# Bottom text window: text slides in from off-screen at the bottom left

**User report (2026-12-19, both games):** "the text on bottom window draw slides in from offscreen from the bottom left."

## Do
- Find what animates it: GemRB's TextArea scrolls new text in (its `SetSpeed` / scroll animation for appended text), a window or control created at (0,0) or off-screen and then moved, or the console/message window's open animation. Check the darksun GUIScripts that build the bottom window (`DSPortraitColumn.py`, `Game.py`, the message window setup) for a position set after the first draw.
- Text should appear in place, as in the originals (DOSBox captures).

## Done when
- A capture of a few frames after a new message line (headless harness screenshots in sequence) shows the text in place from its first frame, in both games; the cause named.
