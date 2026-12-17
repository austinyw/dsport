---
type: task
title: 'DS1: play the CINE.GFF sequences in the observed GOG order'
description: 'Use the GOG timing check and decoded ACF bank directory to build and play the DS1 intro.'
status: draft
task_state: proposed
parent: ds1-intro-cinematic
depends_on: [/tasks/ds1-intro-cinematic.md]
priority: 6
size: L
touches: [tools/cinematics.py, tools/build_game.py, gemrb/GUIScripts/darksun/Start.py, gemrb/GUIScripts/darksun/TextScreen.py, tests/scenarios]
tags: [ds1, cinematics]
---

## Done when

Use [the ACF notes](/reference/ds1-captures.md) and the parent playback check to export banked frames with palette changes, measured holds and still overlays. Source the decree seal from ACF 9. Play via TextScreen or MVE at the observed menu and new-game boundaries, avoiding a duplicate decree. Respect SkipIntroVideos and prove playback, order and dismissal with a DSSHOWINTRO harness scenario alongside ds1_decree.
