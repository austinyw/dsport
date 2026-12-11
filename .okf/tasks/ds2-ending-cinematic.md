---
type: task
title: 'DS2: play 5.FLI with CD track 41 as the final cinematic'
description: 'The original 1.10 has no in-game path to 5.FLI and its music (track 41). The user decided the DS2 port plays it as the ending cinematic, which is what its narration implies.'
status: draft
task_state: in-progress
priority: 7
size: M
depends_on: [/tasks/ds2-area-transition-cinematics.md]
touches: [tools/music.py, tools/build_game.py]
tags: [audio, ds2, cinematics]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-02T07:40:00Z
---

# DS2: play 5.FLI with CD track 41 as the final cinematic

## Goal
The DS2 port shows `5.FLI` with CD track 41 when the game is won.

## Context
- User's decision (2026-12-02, [ds2-class2-songs-decision](/tasks/ds2-class2-songs-decision.md)): "41 is supposed to be the final cinematic, that's what the words imply upon listening."
- [DS2 CD audio tracks](/engine/ds2-cd-audio.md): `n.FLI` plays track n + 36; `5.FLI` has no in-game trigger in 1.10 (only the startup debug switch reaches it), and its timing value is the fixed 4000.
- The other cinematics (`2.FLI`-`4.FLI`, GPL `REQUEST(6, ...)`) are [ds2-area-transition-cinematics](/tasks/ds2-area-transition-cinematics.md); build on how that task plays an FLI with its track.

## Approach
1. Find where DS2 ends: the GPL that runs after the final fight (look for the end-game request or the credits call) and what 1.10 shows there.
2. Play `5.FLI` with track 41 at that point, before the credits. The credits are ready: `TextScreen("D2CREDIT")` plays DS2's nine credit cards (BMP 11166-11174, the `D2CREDIT` 2DA written by `cinematics.ds2`; [ds2-intro-cinematic](/tasks/ds2-intro-cinematic.md)).
3. Scenario: the end trigger starts the cinematic and its music.

## Done when
Winning DS2 in the port plays `5.FLI` with track 41, and a scenario covers the trigger.
