---
type: task
title: 'DS2 region entry speech'
description: 'Convert DS2 SPCHnn.VOC to WAV and play the destination region''s line when the party enters it.'
status: draft
task_state: open
priority: 4
size: M
depends_on: [/tasks/area-transition-confirm.md, /tasks/music-and-sound.md]
touches: [tools/voc.py, tools/build_game.py, tools/rgn2area.py]
tags: [audio, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T20:00:00Z
---

# DS2 region entry speech

## Goal
Entering a DS2 region plays its voice line (the CD/GOG version's `SPCHnn.VOC`), as the original does during its loading screen.

## Context
- [Area transition screens](/engine/area-transition-screens.md): the hypothesis that SPCH50–65 are keyed by region id, lengths 2–145 s. A GemRB load is far shorter, so the line plays on area entry, not on the load screen.
- [Music and sound](/tasks/music-and-sound.md) does the general VOC conversion (`tools/voc.py` already turns VOC into WAV).

## Approach
Convert the region lines to WAV in the build; have the area's entry script (or the area-change hook) play the line once per entry. Check from the confirm task whether the original blocks input while it plays.

## Done when
A DS2 scenario that enters a region with a line logs the sound starting (GemRB.log) and the game carries on.

## Depends on
- [area-transition-confirm](/tasks/area-transition-confirm.md)
- [Music and sound](/tasks/music-and-sound.md)
- The DS2 port as a whole: DS1 comes first ([Port decisions](/decisions/port-decisions.md)).
