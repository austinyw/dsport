---
type: task
title: 'Area transition loading screens'
description: 'Decide how the port shows DS area-transition screens: a near-static picture, with voice lines in DS2.'
status: draft
task_state: done
priority: 3
size: M
depends_on: []
touches: [.okf/engine, tools/build_game.py]
tags: [art, audio, investigation]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T19:00:00Z
---

# Area transition loading screens

## Goal
Work out what the DS games show when the party changes area, and choose how the port reproduces it. Requested by the user, 2026-11-28: the graphic is almost static, but at least DS2 plays voice lines with it.

Result (2026-11-28): findings in [Area transition screens](/engine/area-transition-screens.md) (DS2 SPCHnn likely keyed by region id; DS2 picture candidate BMP 11004 with PAL 1002; DS1 picture not found). Follow-ups: [confirm](area-transition-confirm.md) (needs-user), [load picture](area-load-picture.md), [DS2 entry speech](ds2-region-entry-speech.md).

## Context
- GemRB shows its own loading screen (a random `LOADxx` MOS with a progress bar, `GUILOAD` window) on every area load; nothing DS-specific is wired up yet.
- Related: [Music and sound](/tasks/music-and-sound.md) (VOC conversion, which the voice lines will need), [Cinematics (REQUEST 6)](/tasks/cinematic-requests.md) (full-screen DS pictures).
- Port order is DS1 first, then DS2 ([Port decisions](/decisions/port-decisions.md)).

## Approach
1. Find the screen in both games: which picture/palette files it uses, whether it differs per area, and which voice resources DS2 plays (and whether they depend on the destination). Check DS1 for any sound too.
2. Note when DS shows it (every area change, or only some) and for how long (fixed, or until loading ends).
3. List the options: replace GemRB's `LOADxx` pictures with the converted DS art; a GUIScript tweak to the load window that also plays a sound; or a short screen played on the transition itself. Prefer native GemRB features; an engine change becomes its own task.
4. Record findings in an engine/art concept, and split the implementation into follow-up tasks (art conversion, voice playback). A choice only the user can make goes to a `needs-user` task.

## Done when
The findings concept exists, the chosen approach is written down, and follow-up implementation tasks are filed with honest `depends_on` (voice playback on Music and sound).

## Depends on
- Nothing: this task can start now.
