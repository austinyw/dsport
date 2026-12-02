---
type: task
title: 'DS2 tracks 22-36 and 41: use the unplayed music in the port?'
description: 'The original 1.10 never plays CD tracks 22-36 (DJ class-2 songs) or 41 (5.FLI); the user decides whether the DS2 port uses them.'
status: draft
task_state: done
priority: 8
size: S
depends_on: []
touches: [.okf/tasks/ds2-music-director.md]
tags: [audio, ds2, decision]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# DS2 tracks 22-36 and 41: use the unplayed music in the port?

## Goal
The user decides what the DS2 port does with music the original never plays; the answer goes into [DS2 music from the CD tracks](/tasks/ds2-music-director.md).

**Result (2026-12-02):** tracks 22-36: "keep them in" (read by Claude as option b, restore the intended class-2 pool; it goes into [ds2-music-director](/tasks/ds2-music-director.md)). Track 41: "is supposed to be the final cinematic, that's what the words imply upon listening": [ds2-ending-cinematic](/tasks/ds2-ending-cinematic.md). The same 40 OGG files ship in both releases (GOG `music\Track22.ogg`, Steam `MUSIC\TRACK22.OGG`).

## Context
- [DS2 CD audio tracks](/engine/ds2-cd-audio.md), section "Unreachable songs": DJ class-2 songs 21-35 (tracks 22-36, 60-65 s each, region variants for 56, 66 and 1) are the picker's mode-2 pool, disabled in 1.10 by an early return; nothing else plays them. `5.FLI` (track 41) plays only through a startup debug switch.
- The user heard 22-26 as opening credits and 41 as final-boss music (by ear); code shows neither.

## Questions for the user
1. Tracks 22-36: (a) leave them out, faithful to 1.10; (b) restore the intended mode-2 pool (after a region's theme, pick a class-2 song by region, chance B and bucket C), e.g. as extra entries in the area's exploration playlist; (c) another use (credits, a jukebox)?
2. Track 41 / `5.FLI`: leave out, or play it somewhere (the ending)?

## Done when
The answer is recorded here and in ds2-music-director (as its scope), and this task is `done`.
