---
type: task
title: 'DS1: play the ending and the credits from CINE.GFF (ACF 11-13)'
description: 'The won game shows a placeholder text panel (DSCIN100). CINE.GFF holds the real ending (ACF 11-12) and the credits (ACF 13), which tools/acf2mve.py can render once their last opcodes are timed.'
status: draft
task_state: proposed
parent: ds1-intro-playback
depends_on: [/tasks/ds1-intro-playback.md]
priority: 6
size: M
touches: [tools/acf2mve.py, gemrb/GUIScripts/darksun/TextScreen.py, tests/scenarios]
tags: [ds1, cinematics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

**Opened (agent, 2026-12-17):** follow-up of [ds1-intro-playback](/tasks/ds1-intro-playback.md).

## Goal
`TextScreen("DSCIN100")` (GPL 62) plays the ending movie and the credits in place of the "Victory!" panel.

## Do
- Add ACF 11-12 (track 28) and 13 (track 29) to `acf2mve.MOVIES`. Their unknown operands: 127 (a zoom or pan from BMP 7 to 9/8 in ACF 11), 60 with 10 and 15, 63 with speed 0, 101 (music fade in).
- Look for their handlers in DSUN.EXE. If they stay unclear, ask the user for a recording of the ending.
- Play them at DSCIN100 and then end the game as D2CREDIT does; an ending is never skipped by SkipIntroVideos.
- Prove it with a scenario (`movies` in the scenario format).

## Justification
The player who finishes DS1 sees a one-line text panel, while the original's ending is in the installed game's files and the renderer for it exists now.
