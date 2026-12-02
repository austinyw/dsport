---
type: task
title: 'DS2 CD audio tracks: where each one is played'
description: 'Find in DS2''s code and data which event plays each CD audio track (MUSIC\\TrackNN.ogg), so the port knows what to play where.'
status: draft
task_state: done
priority: 6
size: M
depends_on: []
touches: [.okf/engine/area-transition-screens.md, .okf/conversion/music-conversion.md]
tags: [audio, ds2, research]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T06:00:00Z
---

# DS2 CD audio tracks: where each one is played

## Goal
Result (2026-12-01): track = song + 1 (code); 02-11 combat, 12-21 exploration (19 = region 1), 22-36 DJ class-2 songs (trigger not found), 37-41 = 1.FLI-5.FLI (2-4 from GPL REQUEST 6 in GPL 200/124/1, 5 not found). Table in [DS2 CD audio tracks](/engine/ds2-cd-audio.md); follow-ups [ds2-cd-class2-trigger](/tasks/ds2-cd-class2-trigger.md), [ds2-music-director](/tasks/ds2-music-director.md).

A table of DS2's CD audio tracks 02–41 (GOG: `MUSIC\TrackNN.ogg`; track 01 is the data track `game.gog`) with the event that plays each one (region, cutscene, combat, credits) and where that is in the code or GPL data.

## Context
- By ear (user, 2026-12-01; [Area transition screens](/engine/area-transition-screens.md)): 22–26 probably opening credits; 37 opening cinematic; 38 the cutscene before entering the inside of the volcano; 39 a Lord Warrior, probably the Tarrasque summoning; 41 probably the final boss. The user is not sure where the rest come from and relies on this static analysis.
- Durations: 02–21 run 94–175 s (music), 22–36 60–65 s, 37: 128 s, 38: 39 s, 39: 66 s, 40: 34 s, 41: 158 s.
- Look for the CD play calls (MSCDEX / the sound driver's Red Book play; track numbers as immediates or tables) in the DS2 disassembly and the GPL scripts.

## Done when
The concept lists each track with its trigger, marked confirmed (code reference) or by ear.
