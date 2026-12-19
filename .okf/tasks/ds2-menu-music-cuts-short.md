---
type: task
title: 'DS2: menu music restarts before the song ends'
description: 'The DS2 start menu music starts over before the song has finished.'
status: draft
task_state: open
priority: 2
size: S
depends_on: []
touches: [tools/ds2music.py, gemrb/GUIScripts/darksun/Start.py]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T04:00:00Z
---

# DS2: menu music restarts before the song ends

**User report (2026-12-19, play-test of DS2 on Windows; may apply to DS1 too):**
"menu music repeats before finishing the song"

**Background:** [ds2-start-menu-music](/tasks/ds2-start-menu-music.md) (done 2026-12-12) made `ds2music.py` write `theme.mus` from ds2title's entries (CD track 02, song 1). The playlist probably loops before the track's real end: a wrong segment list or length, or only part of the track converted.

## Do
- Compare the converted audio's length and the `.mus` entries with CD track 02 (and with how the original plays it on its menu). Check DS1's `theme.mus` the same way.

## Done when
- The menu plays the whole song before it loops, shown by the files' durations and the `.mus` entries before/after; DS1 checked.
